// swift blender/web/titles.swift  (from the repository root)
// Vector lettering for the cover, taken from the bundled Ma Shan Zheng (OFL).
import Foundation
import CoreGraphics
import CoreText

let file=URL(fileURLWithPath:"blender/lettering/MaShanZheng-Regular.ttf")
let font=CTFontCreateWithGraphicsFont(CGFont(CGDataProvider(url:file as CFURL)!)!,1000,nil,nil)
func point(_ p:CGPoint)->String { "\(Int(p.x.rounded())) \(Int(p.y.rounded()))" }
for (id,characters) in [("title","桃花源记"),("archive","旧版画册"),("pier","柳汀四时"),("spring","武陵春"),("petal","绮春"),("rain","听雨"),("ink","墨渡")] {
    var letters = ""
    var all = CGRect.null
    for (i,letter) in characters.utf16.enumerated() {
        var code=letter,glyph=CGGlyph()
        precondition(CTFontGetGlyphsForCharacters(font,&code,&glyph,1))
        let offsets=[0,35,-28,26]
        var t=CGAffineTransform(a:1,b:0,c:0,d:-1,tx:CGFloat(i)*974,ty:CGFloat(offsets[i]))
        let outline = CTFontCreatePathForGlyph(font,glyph,&t)!
        all=all.union(outline.boundingBoxOfPath)
        var d=""
        outline.applyWithBlock { ref in
            let path=ref.pointee, pts=path.points
            switch path.type {
            case .moveToPoint:d+="M"+point(pts[0])
            case .addLineToPoint:d+="L"+point(pts[0])
            case .addQuadCurveToPoint:d+="Q"+point(pts[0])+" "+point(pts[1])
            case .addCurveToPoint:d+="C"+point(pts[0])+" "+point(pts[1])+" "+point(pts[2])
            case .closeSubpath:d+="Z"
            @unknown default: fatalError("Unexpected path")
            }
        }
        letters+="<path d=\"\(d)\"/>"
    }
    let box=all.insetBy(dx:-5,dy:-5).integral
    let result="<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"\(point(box.origin)) \(Int(box.width)) \(Int(box.height))\" fill=\"#fff8e9\"><title>\(characters)</title>\(letters)</svg>\n"
    try result.write(toFile:"src/gallery/images/\(id).svg",atomically:true,encoding:.utf8)
}
