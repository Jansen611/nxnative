// iOS side artwork shown behind a centred 16:9 game picture.
#import <UIKit/UIKit.h>

typedef NS_ENUM(NSInteger, DmWidescreenArtwork) {
    DmWidescreenArtworkNone,
    DmWidescreenArtworkFirst,
    DmWidescreenArtworkSecond,
    DmWidescreenArtworkSolid,
};

@interface DmWidescreenArt : UIView
// Create non-interactive artwork views from a directory of four PNG panels.
+ (instancetype)CreateWithDirectory:(NSString *)directory;
// Present one artwork style alongside the current game picture.
- (void)SetArtwork:(DmWidescreenArtwork)artwork pictureFrame:(CGRect)pictureFrame;
// Keep an existing style aligned when the game picture moves or disappears.
- (void)SetPictureFrame:(CGRect)pictureFrame;
@end
