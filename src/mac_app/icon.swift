// アプリのアイコンを描く   swift icon.swift <出力png> [full]
import Cocoa
let r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: r)
func c(_ h: Int) -> NSColor { NSColor(red: CGFloat(h >> 16 & 255) / 255, green: CGFloat(h >> 8 & 255) / 255, blue: CGFloat(h & 255) / 255, alpha: 1) }
let full = CommandLine.arguments.count > 2   // 余白と角丸のない版（スマホ用）
if full { let t = NSAffineTransform(); t.scale(by: 1024.0 / 824); t.translateX(by: -100, yBy: -100); t.concat() }
let box = full ? NSBezierPath(rect: NSRect(x: 100, y: 100, width: 824, height: 824)) : NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
NSGradient(starting: c(0x4FA3D9), ending: c(0xBFE3F5))!.draw(in: box, angle: -90); box.addClip()
func line(_ p: [(Double, Double)], _ h: Int, _ w: CGFloat = 40) { let b = NSBezierPath(); b.move(to: NSPoint(x: p[0].0, y: p[0].1)); for i in stride(from: 1, to: p.count, by: 3) { b.curve(to: NSPoint(x: p[i+2].0, y: p[i+2].1), controlPoint1: NSPoint(x: p[i].0, y: p[i].1), controlPoint2: NSPoint(x: p[i+1].0, y: p[i+1].1)) }; b.lineWidth = w; b.lineCapStyle = .round; c(h).setStroke(); b.stroke() }
func shape(_ p: [(Double, Double)], _ h: Int) { let b = NSBezierPath(); b.move(to: NSPoint(x: p[0].0, y: p[0].1)); for q in p.dropFirst() { b.line(to: NSPoint(x: q.0, y: q.1)) }; b.close(); b.lineJoinStyle = .round; b.lineWidth = 24; c(h).setFill(); c(h).setStroke(); b.fill(); b.stroke() }
shape([(560, 400), (800, 690), (1040, 400)], 0x5E7F8C)                                   // 奥の山
shape([(60, 380), (400, 800), (740, 380)], 0x3F6473)                                     // 男体山
shape([(302, 690), (400, 802), (498, 690), (450, 715), (412, 672), (360, 722)], 0xF7FBFF)  // 雪
let hill = NSBezierPath(); hill.move(to: NSPoint(x: 60, y: 60)); hill.line(to: NSPoint(x: 60, y: 430)); hill.curve(to: NSPoint(x: 980, y: 430), controlPoint1: NSPoint(x: 340, y: 540), controlPoint2: NSPoint(x: 700, y: 400)); hill.line(to: NSPoint(x: 980, y: 60)); hill.close(); c(0x2F7A4B).setFill(); hill.fill()
line([(60, 210), (330, 200), (420, 400), (980, 360)], 0xF68B1E, 58)
line([(420, 60), (520, 260), (700, 200), (980, 240)], 0xFFD92E, 58)
for (x, y) in [(238.0, 236.0), (515.0, 343.0), (760.0, 372.0), (672.0, 219.0)] { let d = NSBezierPath(ovalIn: NSRect(x: x - 42, y: y - 42, width: 84, height: 84)); NSColor.white.setFill(); d.fill(); d.lineWidth = 15; c(0x16382A).setStroke(); d.stroke() }
try! r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))
