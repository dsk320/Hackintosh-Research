import CoreGraphics
import Foundation

var count: UInt32 = 0
guard CGGetActiveDisplayList(0, nil, &count) == .success else {
    print("无法读取活动屏幕数量。")
    exit(1)
}
guard count > 0 else {
    print("没有活动屏幕。")
    exit(0)
}

var displays = [CGDirectDisplayID](repeating: 0, count: Int(count))
var found: UInt32 = 0
guard CGGetActiveDisplayList(count, &displays, &found) == .success else {
    print("无法读取活动屏幕列表。")
    exit(1)
}

for (index, display) in displays.prefix(Int(found)).enumerated() {
    let label = "屏幕 \(index + 1)"
    guard let mode = CGDisplayCopyDisplayMode(display) else {
        print("\(label)  无法读取当前显示模式。")
        continue
    }
    let hz = mode.refreshRate
    let rate = hz.isFinite && hz > 0 ? String(format: "%.3f Hz", hz) : "无法判断"
    print("\(label)  逻辑 \(mode.width) × \(mode.height)  " +
          "像素 \(mode.pixelWidth) × \(mode.pixelHeight)  刷新率 \(rate)")
}
