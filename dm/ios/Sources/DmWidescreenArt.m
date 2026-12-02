// Optional side artwork; the caller decides whether a verified scene may show it.
#import "DmWidescreenArt.h"
#include "DmWidescreenArtLayout.h"

@interface DmWidescreenArt ()
@property (nonatomic, strong) UIView *LeftPanel;
@property (nonatomic, strong) UIView *RightPanel;
@property (nonatomic, strong) UIImageView *LeftImage;
@property (nonatomic, strong) UIImageView *RightImage;
@property (nonatomic, strong) NSArray<UIImage *> *Images;
@property (nonatomic) CGRect PictureFrame;
@property (nonatomic) DmWidescreenArtwork Artwork;
@end

@implementation DmWidescreenArt
// Create clipped panels only when all four artwork images are available.
+ (instancetype)CreateWithDirectory:(NSString *)directory {
    NSMutableArray<UIImage *> *IMAGES = [NSMutableArray array];
    for (NSString *NAME in @[@"main-menu-left.png", @"main-menu-right.png",
                              @"character-select-left.png", @"character-select-right.png"]) {
        UIImage *IMAGE = [UIImage imageWithContentsOfFile:[directory stringByAppendingPathComponent:NAME]];
        if (!IMAGE) return nil;
        [IMAGES addObject:IMAGE];
    }
    DmWidescreenArt *ART = [[self alloc] initWithFrame:CGRectZero];
    ART.userInteractionEnabled = NO;
    ART.backgroundColor = UIColor.clearColor;
    ART.hidden = YES;
    ART.Images = IMAGES;
    ART.LeftPanel = [UIView new];
    ART.RightPanel = [UIView new];
    ART.LeftPanel.clipsToBounds = YES;
    ART.RightPanel.clipsToBounds = YES;
    ART.LeftImage = [UIImageView new];
    ART.RightImage = [UIImageView new];
    ART.LeftImage.contentMode = UIViewContentModeScaleToFill;
    ART.RightImage.contentMode = UIViewContentModeScaleToFill;
    [ART.LeftPanel addSubview:ART.LeftImage];
    [ART.RightPanel addSubview:ART.RightImage];
    [ART addSubview:ART.LeftPanel];
    [ART addSubview:ART.RightPanel];
    return ART;
}

// Update the requested style and the game rectangle, both in this view's coordinates.
- (void)SetArtwork:(DmWidescreenArtwork)artwork pictureFrame:(CGRect)pictureFrame {
    if (self.Artwork == artwork && CGRectEqualToRect(self.PictureFrame, pictureFrame)) return;
    self.Artwork = artwork;
    self.PictureFrame = pictureFrame;
    self.hidden = artwork == DmWidescreenArtworkNone;
    [self setNeedsLayout];
    if (!self.hidden) [self layoutIfNeeded];
}

// Reapply the current style to a changed game rectangle.
- (void)SetPictureFrame:(CGRect)pictureFrame {
    [self SetArtwork:self.Artwork pictureFrame:pictureFrame];
}

// Keep the central game rectangle untouched and clip the art at its outer edge.
- (void)layoutSubviews {
    [super layoutSubviews];
    DmWidescreenArtRects RECTANGLES = DmWidescreenArtLayout(self.bounds, self.PictureFrame);
    if (self.Artwork < DmWidescreenArtworkMain || self.Artwork > DmWidescreenArtworkLoading || !RECTANGLES.Visible) {
        self.hidden = YES;
        return;
    }
    self.hidden = NO;
    self.LeftPanel.frame = RECTANGLES.LeftPanel;
    self.RightPanel.frame = RECTANGLES.RightPanel;
    BOOL LOADING = self.Artwork == DmWidescreenArtworkLoading;
    UIColor *BACKGROUND = LOADING ? [UIColor colorWithRed:243.0 / 255.0 green:243.0 / 255.0 blue:243.0 / 255.0 alpha:1] : UIColor.clearColor;
    self.LeftPanel.backgroundColor = self.RightPanel.backgroundColor = BACKGROUND;
    self.LeftImage.hidden = self.RightImage.hidden = LOADING;
    if (LOADING) return;
    NSUInteger INDEX = self.Artwork == DmWidescreenArtworkMain ? 0 : 2;
    self.LeftImage.image = self.Images[INDEX];
    self.RightImage.image = self.Images[INDEX + 1];
    self.LeftImage.frame = RECTANGLES.LeftImage;
    self.RightImage.frame = RECTANGLES.RightImage;
}
@end
