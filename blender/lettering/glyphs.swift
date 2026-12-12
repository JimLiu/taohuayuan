// Rasterise only the printed characters. No system font installation and no
// browser-side font substitution. Each grayscale tile is one optical em.
import Foundation
import CoreGraphics
import CoreText

let input = CommandLine.arguments
let provider = CGDataProvider(url: URL(fileURLWithPath: input[1]) as CFURL)!
let side = Int(input[2])!
let face = CTFontCreateWithGraphicsFont(CGFont(provider)!, 1000, nil, nil)
let context = CGContext(data:nil, width:side, height:side, bitsPerComponent:8,
                        bytesPerRow:side, space:CGColorSpaceCreateDeviceGray(),
                        bitmapInfo:CGImageAlphaInfo.none.rawValue)!
let tile = CGRect(x:0, y:0, width:side, height:side)

for letter in input[3] {
    var code = letter.utf16.first!
    var glyph = CGGlyph()
    guard letter.utf16.count == 1, CTFontGetGlyphsForCharacters(face, &code, &glyph, 1),
          let shape = CTFontCreatePathForGlyph(face, glyph, nil)
    else { fatalError("Missing calligraphy for \(letter)") }

    let box = shape.boundingBoxOfPath
    let shrink = "，。、".contains(letter) ? 0.86 : 1.0
    let scale = CGFloat(side) * 0.000977 * shrink
    // Ma Shan Zheng's ideographs are centred at y=353. Punctuation uses
    // its own bearings, including the upper marks in quoted speech.
    let centreY = "，。、“”".contains(letter) ? 353.0 : box.midY
    context.setFillColor(gray:0, alpha:1)
    context.fill(tile)
    context.saveGState()
    context.translateBy(x:CGFloat(side)/2, y:CGFloat(side)/2)
    context.scaleBy(x:scale, y:scale)
    context.translateBy(x:-box.midX, y:-centreY)
    context.setFillColor(gray:1, alpha:1)
    context.addPath(shape)
    context.fillPath()
    context.restoreGState()
    FileHandle.standardOutput.write(Data(bytes:context.data!, count:side*side))
}
