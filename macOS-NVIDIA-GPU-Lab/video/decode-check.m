// Standalone GA10x VideoToolbox probe for the synthetic inputs made by verify.sh.
// Each invocation loads exactly one trusted local build of mickys/nvenc.
#import <Foundation/Foundation.h>
#import <VideoToolbox/VideoToolbox.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <mach-o/dyld.h>
#include <sys/resource.h>
#include <unistd.h>

static void check(bool ok, const char *why) {
    if (!ok) {
        fprintf(stderr, "FAIL %s\n", why);
        exit(EXIT_FAILURE);
    }
}

static int open_count(void) {
    int count = 0;
    for (int fd = 0; fd < getdtablesize(); ++fd)
        if (fcntl(fd, F_GETFD) >= 0) ++count;
    return count;
}

static int codec_images(void) {
    int n = 0;
    for (uint32_t i = 0; i < _dyld_image_count(); ++i)
        if (strstr(_dyld_get_image_name(i), "/libnvencvt.dylib")) ++n;
    return n;
}

static void start_codec(const char *path) {
    check(codec_images() == 0, "an NVENC VT library was already loaded");
    void *lib = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!lib) {
        fprintf(stderr, "%s\n", dlerror());
        exit(EXIT_FAILURE);
    }
    OSStatus (*reg)(int) = (OSStatus (*)(int))dlsym(lib, "NVEncVT_Register");
    int *family = dlsym(lib, "gNvencvtGpu");
    check(reg && family, "expected upstream registration ABI");
    OSStatus rc = reg(1200);
    // On GA10x the upstream API can report no encoder while registering both decoders.
    check(*family == 3 && (rc == noErr || rc == kVTCouldNotFindVideoEncoderErr), "GA10x required");
    check(VTIsHardwareDecodeSupported('av01') && VTIsHardwareDecodeSupported('vp09'), "hardware codecs");
}

enum { Frames = 8 };
typedef struct {
    unsigned width, height, depth;
    const uint8_t *reference;
    unsigned seen;
    uint64_t differences;
} Compare;

static void frame(void *ctx, void *src, OSStatus status, VTDecodeInfoFlags flags,
                  CVImageBufferRef image, CMTime pts, CMTime duration) {
    (void)src;
    (void)duration;
    Compare *c = ctx;
    check(!status && image && !(flags & kVTDecodeInfo_FrameDropped), "output frame");
    check(CVPixelBufferGetWidth(image) == c->width && CVPixelBufferGetHeight(image) == c->height &&
          CVPixelBufferGetIOSurface(image) && CVPixelBufferGetPlaneCount(image) == 2, "biplanar IOSurface");
    int64_t i = CMTimeConvertScale(pts, 30, kCMTimeRoundingMethod_RoundTowardZero).value;
    check(i >= 0 && i < Frames, "timestamp");
    check(!CVPixelBufferLockBaseAddress(image, kCVPixelBufferLock_ReadOnly), "pixel map");
    size_t pixels = (size_t)c->width * c->height, bpp = c->depth == 8 ? 1 : 2;
    const uint8_t *ref = c->reference + i * (pixels * 3 / 2) * bpp;
    uint64_t diff = 0;
    // VT uses NV12 or P010. FFmpeg references use planar I420 or yuv420p10le.
    for (int component = 0; component < 3; ++component) {
        int p = component != 0;
        size_t stride = CVPixelBufferGetBytesPerRowOfPlane(image, p);
        size_t w = c->width >> p, h = c->height >> p;
        const uint8_t *base = CVPixelBufferGetBaseAddressOfPlane(image, p);
        check(base && stride >= c->width * bpp && CVPixelBufferGetHeightOfPlane(image, p) >= h, "plane");
        for (size_t y = 0; y < h; ++y) {
            const uint8_t *row = base + y * stride;
            for (size_t x = 0; x < w; ++x) {
                size_t k = (x << p) + (component == 2);
                unsigned got = bpp == 1 ? row[k] : ((const uint16_t *)row)[k] >> 6;
                unsigned wanted = bpp == 1 ? ref[x] : ((const uint16_t *)ref)[x];
                diff += got != wanted;
            }
            ref += w * bpp;
        }
    }
    CVPixelBufferUnlockBaseAddress(image, kCVPixelBufferLock_ReadOnly);
    unsigned previous = __atomic_fetch_or(&c->seen, 1u << i, __ATOMIC_RELAXED);
    check(!(previous & (1u << i)), "duplicate output");
    __atomic_fetch_add(&c->differences, diff, __ATOMIC_RELAXED);
}

static void decode(NSString *file, bool vp9, unsigned depth, dispatch_group_t barrier,
                   int allowance, int *unparked, int attempts) {
    __attribute__((objc_precise_lifetime)) NSData *ivf = [NSData dataWithContentsOfFile:[file stringByAppendingString:@".ivf"]];
    __attribute__((objc_precise_lifetime)) NSData *yuv = [NSData dataWithContentsOfFile:[file stringByAppendingString:@".yuv"]];
    const uint8_t *in = ivf.bytes;
    check(ivf.length > 32 && !memcmp(in, "DKIF", 4) && !memcmp(in + 8, vp9 ? "VP90" : "AV01", 4), "IVF");
    unsigned w = in[12] + 256u * in[13], h = in[14] + 256u * in[15];
    check(w && h && !(w % 2 || h % 2) && w <= 1920 && h <= 1080, "synthetic dimensions");
    check(yuv.length == (size_t)Frames * w * h * 3 / 2 * (depth == 8 ? 1 : 2), "reference length");
    Compare c = { w, h, depth, yuv.bytes, 0, 0 };
    uint8_t av1c[] = {0x81, 8, depth == 8 ? 0x0c : 0x4c, 0};
    uint8_t vpcc[] = {1, 0, 0, 0, 0, 10, 0x82, 1, 1, 1, 0, 0};
    NSDictionary *atoms = vp9 ? @{@"vpcC":[NSData dataWithBytes:vpcc length:sizeof vpcc]}
                               : @{@"av1C":[NSData dataWithBytes:av1c length:sizeof av1c]};
    NSDictionary *ext = @{(id)kCMFormatDescriptionExtension_SampleDescriptionExtensionAtoms:atoms};
    CMVideoFormatDescriptionRef fmt = NULL;
    check(!CMVideoFormatDescriptionCreate(NULL, vp9 ? 'vp09' : 'av01', w, h,
          (__bridge CFDictionaryRef)ext, &fmt), "format");
    NSDictionary *spec = @{(id)kVTVideoDecoderSpecification_RequireHardwareAcceleratedVideoDecoder:@YES};
    OSType pixel = depth == 8 ? kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
                              : kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange;
    NSDictionary *attrs = @{(id)kCVPixelBufferPixelFormatTypeKey:@(pixel),
                            (id)kCVPixelBufferIOSurfacePropertiesKey:@{}};
    VTDecompressionOutputCallbackRecord cb = {frame, &c};
    VTDecompressionSessionRef s = NULL;
    if (unparked && *unparked < 0) *unparked = open_count();
    for (int j = 0; j < attempts; ++j) {
        struct rlimit saved;
        check(!getrlimit(RLIMIT_NOFILE, &saved), "getrlimit");
        struct rlimit cap = saved;
        int before = open_count();
        cap.rlim_cur = before + allowance;
        check(cap.rlim_cur < saved.rlim_cur && !setrlimit(RLIMIT_NOFILE, &cap), "set temporary soft limit");
        OSStatus rc = VTDecompressionSessionCreate(NULL, fmt, (__bridge CFDictionaryRef)spec,
                                                  (__bridge CFDictionaryRef)attrs, &cb, &s);
        check(!setrlimit(RLIMIT_NOFILE, &saved), "restore soft limit");
        int after = open_count();
        printf("budget=%d before=%d after=%d expected=%d status=%d\n", allowance, before, after, *unparked, rc);
        check(rc == kVTVideoDecoderMalfunctionErr && !s, "expected a failed decoder open");
        check(after == *unparked, "descriptor count after failed open");
    }
    check(!VTDecompressionSessionCreate(NULL, fmt, (__bridge CFDictionaryRef)spec,
          (__bridge CFDictionaryRef)attrs, &cb, &s), "open hardware session");
    CFTypeRef hw = NULL;
    check(!VTSessionCopyProperty(s, kVTDecompressionPropertyKey_UsingHardwareAcceleratedVideoDecoder,
          NULL, &hw) && hw == kCFBooleanTrue, "hardware acceleration");
    CFRelease(hw);
    if (barrier) {
        dispatch_group_leave(barrier);
        check(!dispatch_group_wait(barrier, dispatch_time(DISPATCH_TIME_NOW, 10 * NSEC_PER_SEC)), "peer");
    }
    size_t pos = 32;
    for (int i = 0; i < Frames; ++i) {
        check(ivf.length - pos >= 12, "IVF packet header");
        uint32_t bytes;
        memcpy(&bytes, in + pos, 4);
        pos += 12;
        check(bytes && bytes <= ivf.length - pos, "IVF payload");
        CMBlockBufferRef block = NULL;
        check(!CMBlockBufferCreateWithMemoryBlock(NULL, NULL, bytes, NULL, NULL, 0, bytes, 0, &block), "block");
        check(!CMBlockBufferAssureBlockMemory(block), "block memory");
        check(!CMBlockBufferReplaceDataBytes(in + pos, block, 0, bytes), "copy packet");
        pos += bytes;
        CMSampleTimingInfo timing = { CMTimeMake(1, 30), CMTimeMake(i, 30), kCMTimeInvalid };
        CMSampleBufferRef sample = NULL;
        check(!CMSampleBufferCreateReady(NULL, block, fmt, 1, 1, &timing, 0, NULL, &sample), "sample");
        check(!VTDecompressionSessionDecodeFrame(s, sample,
              barrier ? kVTDecodeFrame_EnableAsynchronousDecompression : 0, NULL, NULL), "submit");
        CFRelease(sample);
        CFRelease(block);
    }
    check(!VTDecompressionSessionFinishDelayedFrames(s), "drain");
    check(!VTDecompressionSessionWaitForAsynchronousFrames(s), "wait");
    VTDecompressionSessionInvalidate(s);
    CFRelease(s);
    CFRelease(fmt);
    check(yuv.length && c.seen == (1u << Frames) - 1, "all eight timestamps");
    printf("%s %ux%u depth=%u differences=%llu\n", vp9 ? "VP9" : "AV1", w, h, depth, c.differences);
    check(!c.differences, "pixel comparison");
}

int main(int argc, char **argv) {
    @autoreleasepool {
        check(argc == 4, "probe /path/libnvencvt.dylib pair|av1|vp9|grow number");
        setvbuf(stdout, NULL, _IOLBF, 0);
        start_codec(argv[1]);
        int value = atoi(argv[3]), initial = -1;
        if (!strcmp(argv[2], "pair")) {
            check(value == 8 || value == 10, "pair bit depth");
            dispatch_group_t ready = dispatch_group_create();
            dispatch_group_enter(ready);
            dispatch_group_enter(ready);
            dispatch_apply(2, dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t i) {
                @autoreleasepool {
                    NSString *clip = [NSString stringWithFormat:@"av1-%d-%zu", value, i];
                    decode(clip, false, value, ready, 0, NULL, 0);
                }
            });
        } else if (!strcmp(argv[2], "grow")) {
            decode(@"vp9-8-0", true, 8, nil, 0, &initial, 0);
            decode(@"vp9-8-1", true, 8, nil, 17, &initial, 1);
        } else {
            bool vp9 = !strcmp(argv[2], "vp9");
            check((vp9 || !strcmp(argv[2], "av1")) && (value == 7 || value == 29), "codec and budget");
            decode(vp9 ? @"vp9-8-0" : @"av1-8-0", vp9, 8, nil, value, &initial, 3);
        }
        check(codec_images() == 1, "expected one process-local codec library");
    }
}
