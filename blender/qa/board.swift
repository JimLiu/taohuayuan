// Build the lens / timing board from 62 unmodified frames from the finished print.
// swift blender/qa/board.swift /path/to/stills storyboard.jpg
import AppKit
import Foundation

struct Shot {
    let no, title, start, lens: String
}
let args = CommandLine.arguments
precondition(args.count == 3, "Expected a directory containing 01.jpg through 62.jpg and a new output file")
let folder = URL(fileURLWithPath:args[1], isDirectory:true)
let rows = try String(contentsOfFile:"blender/notes/shots.md", encoding:.utf8).split(separator:"\n")
let shots = rows.compactMap { line -> Shot? in
    let parts = line.split(separator:"|").map{$0.trimmingCharacters(in:.whitespaces)}
    guard parts.count == 7, Int(parts[0]) != nil else {return nil}
    return Shot(no:parts[0],title:parts[1],start:parts[2],lens:parts[4])
}
precondition(shots.count == 62)
let cell = 496, gap = 24, pad = 56, top = 164, rowH = 350
let h = rowH * 16 + top + 70
let w = cell * 4 + gap * 3 + pad * 2
let b = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:w,pixelsHigh:h,bitsPerSample:8,
                        samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,
                        bytesPerRow:0,bitsPerPixel:0)!
let ctx = NSGraphicsContext(bitmapImageRep:b)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = ctx
ctx.imageInterpolation = .high

func tint(_ n: Int) -> NSColor {
    NSColor(srgbRed: CGFloat(n >> 16) / 255, green:CGFloat((n >> 8) & 255) / 255, blue: CGFloat(n & 255) / 255,alpha:1)
}
let paper=tint(0xf6f3ea), river=tint(0x173c36), ink=tint(0x314d45), red=tint(0xa43824), slate=tint(0x586761), rule=tint(0xc1c6b8)
let song="STSongti-SC-Bold", sans="PingFangSC-Medium", mono="Menlo"
func label(_ value:String, _ x:Int, _ y:Int, _ face:String, _ size:CGFloat, _ color:NSColor, end:Bool=false) {
    let str = value as NSString
    let attrs:[NSAttributedString.Key:Any] = [.font:NSFont(name:face,size:size) ?? NSFont.systemFont(ofSize:size),.foregroundColor:color]
    let bounds = str.size(withAttributes:attrs)
    str.draw(at:NSPoint(x: CGFloat(x)-(end ? bounds.width : 0), y:CGFloat(h-y)-bounds.height*0.5), withAttributes:attrs)
}
func rect(_ x:Int,_ y:Int,_ dx:Int,_ dy:Int,_ color:NSColor) {
    color.setFill()
    NSRect(x:x,y:h-y-dy,width:dx,height:dy).fill()
}
rect(0,0,w,h,paper)
rect(pad,42,53,69,red)
label("武",pad+11,61,song,28,paper)
label("陵",pad+11,91,song,28,paper)
label("桃花源记",pad+78,73,song,60,river)
label("武陵春    /    写实篇",pad+368,81,sans,26,ink)
label("陶渊明  ·  原作       李立宏  ·  朗读",w-pad,55,sans,21,ink,end:true)
label("62 SHOTS     04:08     1920 × 1080     24 FPS",w-pad,94,mono,20,slate,end:true)
rect(pad,135,w-2*pad,2,rule)
for (k,shot) in shots.enumerated() {
    let file=folder.appendingPathComponent(shot.no+".jpg")
    let im=NSImage(contentsOf:file)!
    let x=pad+(k%4)*(cell+gap), y=top+k/4*rowH
    im.draw(in:NSRect(x:x,y:h-y-279,width:cell,height:279),from:.zero,operation:.copy,fraction:1)
    label(shot.no,x,y+304,mono,22,red)
    label(shot.title,x+41,y+303,sans,23,river)
    label(shot.start,x+cell-108,y+305,mono,18,slate,end:true)
    label(shot.lens,x+cell,y+305,mono,18,slate,end:true)
}
let left=pad+2*(cell+gap), bottom=top+15*rowH
rect(left,bottom,2*cell+gap,279,tint(0xe7ebe1))
label("芳草鲜美，落英缤纷。",left+78,bottom+113,song,43,river)
label("画面取自各镜中段。右侧标注镜头入点与焦距。",left+80,bottom+191,sans,20,slate)
rect(pad,h-75,w-2*pad,2,rule)
label("武陵春     /     镜头索引",pad,h-38,sans,20,river)
label("00:00.000     —     04:08.000",w-pad,h-38,mono,18,slate,end:true)
NSGraphicsContext.restoreGraphicsState()
let data = b.representation(using:.jpeg,properties:[.compressionFactor:0.92])!
try data.write(to:URL(fileURLWithPath:args[2]),options:.withoutOverwriting)
print("Contact sheet",w,h,data.count)
