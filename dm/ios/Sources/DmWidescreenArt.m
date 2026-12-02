// Optional side artwork; the caller decides whether a verified scene may show it.
#import "DmWidescreenArt.h"
#include "DmWidescreenArtLayout.h"

@interface DmWidescreenArt ()
@property (nonatomic, strong) UIView *LeftPanel;
@property (nonatomic, strong) UIView *RightPanel;
@property (nonatomic, strong) UIImageView *LeftImage;
@property (nonatomic, strong) UIImageView *RightImage;
@property (nonatomic, strong) NSArray<UIImage *> *Images;
@property (nonatomic, strong) UIColor *SolidColour;
@property (nonatomic) CGFloat ArtworkAspect;
@property (nonatomic) CGRect PictureFrame;
@property (nonatomic) DmWidescreenArtwork Artwork;
@end

@implementation DmWidescreenArt
// Create clipped panels only when the manifest and all four images are valid.
+ (instancetype)CreateWithDirectory:(NSString *)directory {
    NSData *DATA = [NSData dataWithContentsOfFile:[directory stringByAppendingPathComponent:@"widescreen_art.json"]];
    id MANIFEST = DATA ? [NSJSONSerialization JSONObjectWithData:DATA options:0 error:NULL] : nil;
    if (![MANIFEST isKindOfClass:NSDictionary.class]) return nil;
    id NAMES = MANIFEST[@"panels"], SIZE = MANIFEST[@"size"], COLOUR = MANIFEST[@"background"];
    if (![NAMES isKindOfClass:NSArray.class] || [NAMES count] != 4 ||
        ![SIZE isKindOfClass:NSArray.class] || [SIZE count] != 2 ||
        ![COLOUR isKindOfClass:NSArray.class] || [COLOUR count] != 3) return nil;
    for (id VALUE in SIZE) if (![VALUE isKindOfClass:NSNumber.class] || !isfinite([VALUE doubleValue]) ||
                               [VALUE doubleValue] <= 0 || [VALUE doubleValue] > 8192) return nil;
    for (id VALUE in COLOUR) if (![VALUE isKindOfClass:NSNumber.class] || !isfinite([VALUE doubleValue]) ||
                                 [VALUE doubleValue] < 0 || [VALUE doubleValue] > 255) return nil;
    NSMutableArray<UIImage *> *IMAGES = [NSMutableArray array];
    NSMutableSet<NSString *> *SEEN = [NSMutableSet set];
    for (id NAME in NAMES) {
        if (![NAME isKindOfClass:NSString.class] || ![NAME length] ||
            ![NAME isEqualToString:[NAME lastPathComponent]] || [NAME containsString:@"\\"] ||
            ![[NAME lowercaseString] hasSuffix:@".png"] || [SEEN containsObject:NAME]) return nil;
        [SEEN addObject:NAME];
        UIImage *IMAGE = [UIImage imageWithContentsOfFile:[directory stringByAppendingPathComponent:NAME]];
        if (!IMAGE) return nil;
        [IMAGES addObject:IMAGE];
    }
    DmWidescreenArt *ART = [[self alloc] initWithFrame:CGRectZero];
    ART.userInteractionEnabled = NO;
    ART.backgroundColor = UIColor.clearColor;
    ART.hidden = YES;
    ART.Images = IMAGES;
    ART.ArtworkAspect = [SIZE[0] doubleValue] / [SIZE[1] doubleValue];
    ART.SolidColour = [UIColor colorWithRed:[COLOUR[0] doubleValue] / 255.0
                                     green:[COLOUR[1] doubleValue] / 255.0
                                      blue:[COLOUR[2] doubleValue] / 255.0 alpha:1];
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
    DmWidescreenArtRects RECTANGLES = DmWidescreenArtLayout(self.bounds, self.PictureFrame, self.ArtworkAspect);
    if (self.Artwork < DmWidescreenArtworkFirst || self.Artwork > DmWidescreenArtworkSolid || !RECTANGLES.Visible) {
        self.hidden = YES;
        return;
    }
    self.hidden = NO;
    self.LeftPanel.frame = RECTANGLES.LeftPanel;
    self.RightPanel.frame = RECTANGLES.RightPanel;
    BOOL SOLID = self.Artwork == DmWidescreenArtworkSolid;
    UIColor *BACKGROUND = SOLID ? self.SolidColour : UIColor.clearColor;
    self.LeftPanel.backgroundColor = self.RightPanel.backgroundColor = BACKGROUND;
    self.LeftImage.hidden = self.RightImage.hidden = SOLID;
    if (SOLID) return;
    NSUInteger INDEX = self.Artwork == DmWidescreenArtworkFirst ? 0 : 2;
    self.LeftImage.image = self.Images[INDEX];
    self.RightImage.image = self.Images[INDEX + 1];
    self.LeftImage.frame = RECTANGLES.LeftImage;
    self.RightImage.frame = RECTANGLES.RightImage;
}
@end
