import Foundation
import AVFoundation

func samples(_ asset: AVAsset, _ track: AVAssetTrack) -> Bool {
    do {
        let reader = try AVAssetReader(asset: asset)
        let isVideo = track.mediaType == .video
        let cfg: [String:Any] = isVideo ?
            [kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange] :
            [AVFormatIDKey:kAudioFormatLinearPCM]
        let output = AVAssetReaderTrackOutput(track:track,outputSettings:cfg)
        guard reader.canAdd(output) else {fputs("Cannot add\n",stderr);return false}
        reader.add(output)
        guard reader.startReading() else {fputs("Cannot start \(String(describing:reader.error))\n",stderr);return false}
        defer {reader.cancelReading()}
        guard let block = output.copyNextSampleBuffer() else {fputs("Cannot read \(String(describing:reader.error))\n",stderr);return false}
        if isVideo {return CMSampleBufferGetImageBuffer(block) != nil}
        return CMSampleBufferGetNumSamples(block)>0
    } catch {fputs("Error \(error)\n",stderr);return false}
}

let url = URL(fileURLWithPath:CommandLine.arguments[1])
let a = AVURLAsset(url:url,options:[AVURLAssetPreferPreciseDurationAndTimingKey:true])
let v = a.tracks(withMediaType:.video)
let u = a.tracks(withMediaType:.audio)
let subs = a.tracks(withMediaType:.subtitle)
var marks:[[Any]] = []
for l in a.availableChapterLocales {
    let groups = a.chapterMetadataGroups(withTitleLocale:l,containingItemsWithCommonKeys:nil)
    for ch in groups {
        let r = ch.timeRange
        marks.append([Int((r.start.seconds*1000).rounded()),Int((r.end.seconds*1000).rounded()),ch.items.first?.stringValue ?? ""])
    }
    if !marks.isEmpty {break}
}
let report:[String:Any] = [
    "playable":a.isPlayable, "seconds":a.duration.seconds, "video":v.map{$0.isEnabled},
    "audio":u.map{$0.isEnabled}, "subtitles":subs.map{$0.isEnabled},
    "audioNames":a.mediaSelectionGroup(forMediaCharacteristic:.audible)?.options.map{$0.displayName} ?? [],
    "chapters":marks, "decodable":(v+u).map{samples(a,$0)}
]
let data = try JSONSerialization.data(withJSONObject:report,options:[.sortedKeys,.withoutEscapingSlashes])
FileHandle.standardOutput.write(data)
