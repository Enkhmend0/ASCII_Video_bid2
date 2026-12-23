#import <AVFoundation/AVFoundation.h>

static NSURL *fileURL(const char *path) {
    return [NSURL fileURLWithPath:[NSString stringWithUTF8String:path]];
}

static int fail(NSString *message, NSError *error) {
    NSLog(@"%@%@", message, error ? [@": " stringByAppendingString:error.localizedDescription] : @"");
    return 1;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        BOOL extract = argc == 4 && strcmp(argv[1], "extract") == 0;
        BOOL mux = argc == 5 && strcmp(argv[1], "mux") == 0;
        if (!extract && !mux) return fail(@"Expected: extract SOURCE PCM or mux SOURCE VIDEO OUTPUT", nil);

        AVURLAsset *source = [AVURLAsset URLAssetWithURL:fileURL(argv[2]) options:nil];
        AVAssetTrack *audio = [source tracksWithMediaType:AVMediaTypeAudio].firstObject;
        if (!audio) return fail(@"The source has no audio track", nil);
        CMTimeRange clip = CMTimeRangeMake(CMTimeMake(39, 1), CMTimeMake(30, 1));
        NSError *error = nil;

        if (extract) {
            AVAssetReader *reader = [[AVAssetReader alloc] initWithAsset:source error:&error];
            if (!reader) return fail(@"Could not open the source", error);
            reader.timeRange = clip;
            AVAssetReaderTrackOutput *output = [[AVAssetReaderTrackOutput alloc]
                initWithTrack:audio outputSettings:@{
                    AVFormatIDKey: @(kAudioFormatLinearPCM),
                    AVLinearPCMBitDepthKey: @16,
                    AVLinearPCMIsFloatKey: @NO
                }];
            if (![reader canAddOutput:output]) return fail(@"Could not configure PCM output", nil);
            [reader addOutput:output];
            if (![reader startReading]) return fail(@"Could not read the source audio", reader.error);

            NSMutableData *pcm = [NSMutableData data];
            CMSampleBufferRef sample;
            while ((sample = [output copyNextSampleBuffer])) {
                CMBlockBufferRef block = CMSampleBufferGetDataBuffer(sample);
                size_t length = CMBlockBufferGetDataLength(block);
                size_t offset = pcm.length;
                [pcm increaseLengthBy:length];
                OSStatus status = CMBlockBufferCopyDataBytes(block, 0, length, (char *)pcm.mutableBytes + offset);
                CFRelease(sample);
                if (status != noErr) return fail(@"Could not read a PCM buffer", nil);
            }
            if (reader.status != AVAssetReaderStatusCompleted || !pcm.length)
                return fail(@"Audio extraction failed", reader.error);
            if (![pcm writeToURL:fileURL(argv[3]) options:NSDataWritingAtomic error:&error])
                return fail(@"Could not write the waveform input", error);
            return 0;
        }

        AVURLAsset *picture = [AVURLAsset URLAssetWithURL:fileURL(argv[3]) options:nil];
        AVAssetTrack *video = [picture tracksWithMediaType:AVMediaTypeVideo].firstObject;
        if (!video) return fail(@"The rendered video is missing", nil);
        AVMutableComposition *composition = [AVMutableComposition composition];
        AVMutableCompositionTrack *videoTrack = [composition addMutableTrackWithMediaType:AVMediaTypeVideo
            preferredTrackID:kCMPersistentTrackID_Invalid];
        AVMutableCompositionTrack *audioTrack = [composition addMutableTrackWithMediaType:AVMediaTypeAudio
            preferredTrackID:kCMPersistentTrackID_Invalid];
        if (![videoTrack insertTimeRange:CMTimeRangeMake(kCMTimeZero, clip.duration)
            ofTrack:video atTime:kCMTimeZero error:&error])
            return fail(@"Could not insert the rendered frames", error);
        if (![audioTrack insertTimeRange:clip ofTrack:audio atTime:kCMTimeZero error:&error])
            return fail(@"Could not insert the original audio", error);

        AVAssetExportSession *export = [AVAssetExportSession exportSessionWithAsset:composition
            presetName:AVAssetExportPresetPassthrough];
        if (!export) return fail(@"Could not create an MP4 export session", nil);
        export.outputFileType = AVFileTypeMPEG4;
        export.outputURL = fileURL(argv[4]);
        [export exportAsynchronouslyWithCompletionHandler:^{
            exit(export.status == AVAssetExportSessionStatusCompleted ? 0 : fail(@"MP4 export failed", export.error));
        }];
        dispatch_main();
    }
}
