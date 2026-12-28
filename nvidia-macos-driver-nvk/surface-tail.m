// Exercise compute writes and partial-page uploads in a disposable process.
// Only use a trusted, private driver executable. No connection to the compositor.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOKit/IOKitLib.h>
#import <IOSurface/IOSurface.h>
#import <objc/runtime.h>
#include <dlfcn.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

@interface NSObject (LocalDevice)
- (instancetype)initWithAcceleratorPort:(mach_port_t)port;
@end

#define CHECK(test) do { if (!(test)) { fprintf(stderr,"check failed at line %d: %s\n",__LINE__,#test); exit(2); } } while (0)

static void *field(id obj, const char *name) {
    Ivar v = class_getInstanceVariable([obj class], name);
    CHECK(v);
    return (unsigned char *)(__bridge void *)obj + ivar_getOffset(v);
}

static unsigned trial(id<MTLDevice> dev, id<MTLCommandQueue> q,
                      id<MTLComputePipelineState> pipeline, BOOL indirect) {
    enum { w=4267, h=2439, pitch=17088, row=17152, offset=256 };
    IOSurfaceRef s = IOSurfaceCreate((__bridge CFDictionaryRef)@{
        (id)kIOSurfaceWidth:@(w), (id)kIOSurfaceHeight:@(h),
        (id)kIOSurfaceBytesPerElement:@4, (id)kIOSurfaceBytesPerRow:@(pitch),
        (id)kIOSurfacePixelFormat:@(0x42475241u)});
    CHECK(s && IOSurfaceGetBytesPerRow(s)==pitch && IOSurfaceGetAllocSize(s)>=pitch*h);
    CHECK(!IOSurfaceLock(s,0,NULL));
    uint8_t *p = IOSurfaceGetBaseAddress(s);
    CHECK(p);
    memset(p,0x55,pitch*h);
    for (unsigned y=0;y<h;y++) {
        memset(p+y*pitch+w*4,0xd7,pitch-w*4);
        p[y*pitch+3]=(uint8_t)(y%251);
    }
    CHECK(!IOSurfaceUnlock(s,0,NULL));
    MTLTextureDescriptor *desc = [MTLTextureDescriptor
        texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm_sRGB width:w height:h mipmapped:NO];
    desc.usage = MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite | MTLTextureUsagePixelFormatView;
    desc.storageMode = MTLStorageModeManaged;
    id<MTLTexture> image = [dev newTextureWithDescriptor:desc iosurface:s plane:0];
    CHECK(image && !*(BOOL *)field(image,"_vramOn"));
    id<MTLBuffer> dst = [dev newBufferWithLength:row*h+2*offset options:MTLResourceStorageModeShared];
    CHECK(dst.contents && dst.length >= row*h+2*offset);
    memset(dst.contents,0xab,row*h+2*offset);
    id<MTLCommandBuffer> cb = [q commandBuffer];
    id<MTLComputeCommandEncoder> enc = [cb computeCommandEncoder];
    [enc setComputePipelineState:pipeline];
    [enc setTexture:image atIndex:4];
    Ivar iv = class_getInstanceVariable([cb class],"_surfInPending");
    CHECK(iv);
    NSUInteger pending=[(NSArray *)object_getIvar(cb,iv) count];
    if (indirect) {
        const uint32_t args[3] = {2,1,1};
        id<MTLBuffer> params = [dev newBufferWithBytes:args length:sizeof(args) options:MTLResourceStorageModeShared];
        CHECK(params.contents && params.length>=sizeof(args) && !memcmp(params.contents,args,sizeof(args)));
        [enc dispatchThreadgroupsWithIndirectBuffer:params indirectBufferOffset:0 threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    } else {
        [enc dispatchThreads:MTLSizeMake(16,8,1) threadsPerThreadgroup:MTLSizeMake(8,8,1)];
    }
    [enc endEncoding];
    id<MTLBlitCommandEncoder> copy = [cb blitCommandEncoder];
    [copy copyFromTexture:image sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
        sourceSize:MTLSizeMake(w,h,1) toBuffer:dst destinationOffset:offset
        destinationBytesPerRow:row destinationBytesPerImage:row*h];
    [copy endEncoding];
    [cb commit];
    [cb waitUntilCompleted];
    CHECK(cb.status==MTLCommandBufferStatusCompleted && !cb.error);
    void *pages = NULL;
    memcpy(&pages,field(image,"_hostPages"),sizeof(pages));
    const uint8_t *data = dst.contents;
    const int bgra[4]={225,188,137,128};
    unsigned writeErrors=0, stray=0, padding=0;
    CHECK(!IOSurfaceLock(s,kIOSurfaceLockReadOnly,NULL));
    const uint8_t *cpu = IOSurfaceGetBaseAddress(s);
    CHECK(cpu);
    for (unsigned y=0;y<h;y++) {
        const uint8_t *line = data + offset + y*row;
        for(unsigned i=0;i<w*4;i++) {
            if (y>=h-8 && i>=(w-16)*4) writeErrors+=abs(line[i]-bgra[i%4])>1;
            else stray+=line[i]!=(i==3 ? (y%251) : 0x55);
        }
        for(unsigned i=w*4;i<row;i++) padding+=line[i]!=0xab;
        for(unsigned i=w*4;i<pitch;i++) padding+=cpu[y*pitch+i]!=0xd7;
    }
    CHECK(!IOSurfaceUnlock(s,kIOSurfaceLockReadOnly,NULL));
    for(unsigned i=0;i<offset;i++) padding+=data[i]!=0xab || data[offset+row*h+i]!=0xab;
    printf("%s pending=%lu pages=%d write=%u stray=%u padding=%u\n",
           indirect ? "indirect" : "direct", (unsigned long)pending,pages!=NULL,writeErrors,stray,padding);
    CFRelease(s);
    return writeErrors || stray || padding || pending!=1 || !pages;
}

int main(int argc,char **argv) { @autoreleasepool {
    CHECK(argc==2);
    const char *share = getenv("NVMTL_NO_SURFACE_SHARE");
    CHECK(share && !strcmp(share,"1"));
    alarm(60);
    setprogname("WindowServer"); // Local driver path selector only.
    CHECK(!strcmp(getprogname(),"WindowServer"));
    CHECK(dlopen(argv[1],RTLD_NOW|RTLD_LOCAL));
    io_service_t port=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("NVAccel"));
    CHECK(port);
    id<MTLDevice> dev=[[NSClassFromString(@"NVMTLDevice") alloc] initWithAcceleratorPort:port];
    IOObjectRelease(port);
    CHECK(dev);
    char a[PATH_MAX], b[PATH_MAX];
    const char *image=class_getImageName([dev class]);
    CHECK(image && realpath(argv[1],a) && realpath(image,b) && !strcmp(a,b));
    NSError *err=nil;
    id<MTLLibrary> lib=[dev newLibraryWithSource:@"#include <metal_stdlib>\nusing namespace metal;\n"
      "kernel void paint(texture2d<float, access::write> dst [[texture(4)]], uint2 p [[thread_position_in_grid]])"
      "{ dst.write(float4(0.25f,0.5f,0.75f,0.5f), p+uint2(4251,2431)); }" options:nil error:&err];
    CHECK(lib);
    id<MTLComputePipelineState> pipeline=[dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"paint"] error:&err];
    id<MTLCommandQueue> q=[dev newCommandQueue];
    CHECK(pipeline && q);
    unsigned bad=0;
    for (int i=0;i<2;i++) @autoreleasepool { bad+=trial(dev,q,pipeline,i!=0); }
    return bad?1:0;
}}
