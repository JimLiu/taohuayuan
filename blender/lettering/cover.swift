// Lay out the film's cover art at print size using an existing render.
// swift blender/lettering/cover.swift scene.png cover.jpg [1920 or 3840]
import Foundation
import CoreGraphics
import CoreText
import ImageIO
import UniformTypeIdentifiers

let args=CommandLine.arguments
guard args.count >= 3, let source=CGImageSourceCreateWithURL(URL(fileURLWithPath:args[1]) as CFURL,nil),
      let plate=CGImageSourceCreateImageAtIndex(source,0,nil) else { fatalError("Supply a 16:9 scene render and a new output path") }
let output=URL(fileURLWithPath:args[2])
let width=args.count==4 ? Int(args[3])! : 1920, height=width*9/16
precondition(width*9==height*16 && plate.width*9==16*plate.height)
let scale=CGFloat(width)/1920
let space=CGColorSpace(name:CGColorSpace.sRGB)!
let ctx=CGContext(data:nil,width:width,height:height,bitsPerComponent:8,bytesPerRow:0,
                  space:space,bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.scaleBy(x:scale,y:scale)
ctx.interpolationQuality = .high
ctx.draw(plate,in:CGRect(x:0,y:0,width:1920,height:1080))

func tint(_ n:Int,_ a:CGFloat=1)->CGColor {
    CGColor(colorSpace:space,components:[CGFloat((n>>16)&255)/255,CGFloat((n>>8)&255)/255,CGFloat(n&255)/255,a])!
}
func pt(_ x:CGFloat,_ y:CGFloat)->CGPoint { CGPoint(x:x,y:1080-y) }
func wash(_ points:[CGFloat],_ colors:[CGColor],from:CGPoint,to:CGPoint){
    let fade=CGGradient(colorsSpace:space,colors:colors as CFArray,locations:points)!
    ctx.drawLinearGradient(fade,start:from,end:to,options:[.drawsBeforeStartLocation,.drawsAfterEndLocation])
}
wash([0,0.17,0.36,0.6,0.81,1],
     [tint(0x081916,0.80),tint(0x0b1d19,0.67),tint(0x0a201b,0.55),tint(0x0c2522,0.10),tint(0x132821,0),tint(0x122521,0.1)],
     from:pt(0,665),to:pt(1920,395))
wash([0,0.55,1],[tint(0x101810,0.09),tint(0x082624,0),tint(0x09221f,0.38)],from:pt(0,0),to:pt(0,1080))
let ivory=tint(0xfff6df), gold=tint(0xf4cf97), grey=tint(0xfff2d4,0.91)
let url=URL(fileURLWithPath:"blender/lettering/MaShanZheng-Regular.ttf")
let brush=CTFontCreateWithGraphicsFont(CGFont(CGDataProvider(url:url as CFURL)!)!,1000,nil,nil)

func rule(_ x:CGFloat,_ y:CGFloat,_ right:CGFloat,_ bottom:CGFloat,_ color:CGColor,_ weight:CGFloat=1){
    ctx.beginPath();ctx.move(to:pt(x,y));ctx.addLine(to:pt(right,bottom))
    ctx.setLineWidth(weight);ctx.setStrokeColor(color);ctx.strokePath()
}
func words(_ text:String,_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ face:String,
           _ color:CGColor,_ kern:CGFloat=0,center:Bool=false) {
    let style=[NSAttributedString.Key(kCTFontAttributeName as String):CTFontCreateWithName(face as CFString,size,nil),
               NSAttributedString.Key(kCTForegroundColorAttributeName as String):color,
               NSAttributedString.Key(kCTKernAttributeName as String):kern] as [NSAttributedString.Key:Any]
    let line=CTLineCreateWithAttributedString(NSAttributedString(string:text,attributes:style))
    let bounds=CTLineGetBoundsWithOptions(line,[.useGlyphPathBounds])
    ctx.textPosition=CGPoint(x:x-(center ? bounds.midX : bounds.minX),y:1080-y-bounds.midY)
    CTLineDraw(line,ctx)
}
func block(_ text:String,_ x:CGFloat,_ y:CGFloat,_ maxSide:CGFloat,_ color:CGColor,_ tilt:CGFloat=0) {
    var char=text.utf16.first!, glyph=CGGlyph()
    guard CTFontGetGlyphsForCharacters(brush,&char,&glyph,1),
          let outline=CTFontCreatePathForGlyph(brush,glyph,nil) else {fatalError(text)}
    let b=outline.boundingBoxOfPath
    let factor=maxSide/max(b.width,b.height)
    ctx.saveGState()
    ctx.translateBy(x:x,y:1080-y)
    ctx.rotate(by:tilt)
    ctx.scaleBy(x:factor,y:factor)
    ctx.translateBy(x:-b.midX,y:-b.midY)
    ctx.addPath(outline);ctx.setFillColor(color);ctx.fillPath()
    ctx.restoreGState()
}
func imprint(_ x:CGFloat,_ y:CGFloat){
    ctx.saveGState()
    ctx.translateBy(x:x,y:1080-y)
    ctx.rotate(by:0.026)
    ctx.setFillColor(tint(0xb53224))
    ctx.addPath(CGPath(roundedRect:CGRect(x:-25,y:-56,width:50,height:112),cornerWidth:7,cornerHeight:6,transform:nil))
    ctx.fillPath()
    ctx.setStrokeColor(tint(0xffd5a7,0.89))
    ctx.setLineWidth(1.55)
    ctx.addPath(CGPath(roundedRect:CGRect(x:-21.6,y:-52.4,width:43.2,height:104.8),cornerWidth:5,cornerHeight:5,transform:nil))
    ctx.strokePath()
    for (i,c) in ["武","陵","春"].enumerated() {block(c,0,CGFloat(1080-33+i*33),31,tint(0xffe4bc))}
    ctx.restoreGState()
}

ctx.saveGState()
ctx.setShadow(offset:CGSize(width:0,height:-5*scale),blur:19*scale,color:tint(0x08130b,0.74))
block("桃",233,483,186,ivory,-0.063)
block("花",427,473,179,ivory,0.019)
block("源",625,487,190,ivory,0.034)
block("记",819,479,171,ivory,-0.047)
ctx.restoreGState()
imprint(949,510)

ctx.setShadow(offset:CGSize(width:0,height:-2*scale),blur:9*scale,color:tint(0x071710,0.93))
rule(150,303,204,303,gold,1.5)
words("陶渊明",227,301,31,"STSongti-SC-Bold",ivory,5)
words("原作",360,303,23,"STSongti-SC-Regular",grey,4)
rule(449,292,449,315,tint(0xffeac7,0.64))
words("李立宏",489,301,31,"STSongti-SC-Bold",ivory,5)
words("朗读",624,303,23,"STSongti-SC-Regular",grey,4)
rule(151,660,952,660,tint(0xffe5ae,0.57),1.1)
let credits:[(CGFloat,String,String)] = [(151,"作者","宝玉"),(320,"制作工具","Codex+Blender"),(674,"模型","GPT 6.3 Astra")]
for (x,label,name) in credits {
    words(label,x,710,23,"STSongti-SC-Bold",gold,5)
    if label=="作者" { words(name,x,770,41,"STSongti-SC-Bold",ivory,8) }
    else { words(name,x,770,37.5,"Baskerville-SemiBold",ivory,0.55) }
}
for x:CGFloat in [280,632]{rule(x,703,x,787,tint(0xffe6bd,0.43),1.1)}

let dest=CGImageDestinationCreateWithURL(output as CFURL,UTType.jpeg.identifier as CFString,1,nil)!
CGImageDestinationAddImage(dest,ctx.makeImage()!,[kCGImageDestinationLossyCompressionQuality:0.95] as CFDictionary)
precondition(CGImageDestinationFinalize(dest))
