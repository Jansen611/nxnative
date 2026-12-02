// Geometry for optional, clipped side artwork around a 16:9 picture.
#ifndef DM_WIDESCREEN_ART_LAYOUT_H
#define DM_WIDESCREEN_ART_LAYOUT_H

#include <CoreGraphics/CoreGraphics.h>
#include <math.h>
#include <stdbool.h>

typedef struct {
    CGRect LeftPanel;
    CGRect RightPanel;
    CGRect LeftImage;
    CGRect RightImage;
    bool Visible;
} DmWidescreenArtRects;

// Place the artwork beside each edge without covering the picture.
static inline DmWidescreenArtRects DmWidescreenArtLayout(CGRect bounds, CGRect picture, CGFloat artworkAspect) {
    DmWidescreenArtRects result = {0};
    CGFloat width = picture.size.width, height = picture.size.height;
    if (!isfinite(bounds.origin.x) || !isfinite(bounds.origin.y) ||
        !isfinite(bounds.size.width) || !isfinite(bounds.size.height) ||
        !isfinite(picture.origin.x) || !isfinite(picture.origin.y) || !isfinite(width) || !isfinite(height) ||
        bounds.size.width <= bounds.size.height || height <= 0 || width <= 0 ||
        !isfinite(artworkAspect) || artworkAspect <= 0 ||
        fabs(width / height - 16.0 / 9.0) >= 0.01 ||
        CGRectGetMinX(picture) < CGRectGetMinX(bounds) || CGRectGetMaxX(picture) > CGRectGetMaxX(bounds) ||
        CGRectGetMinY(picture) < CGRectGetMinY(bounds) || CGRectGetMaxY(picture) > CGRectGetMaxY(bounds)) return result;
    CGFloat artWidth = height * artworkAspect;
    CGFloat leftWidth = fmin(artWidth, CGRectGetMinX(picture) - CGRectGetMinX(bounds));
    CGFloat rightWidth = fmin(artWidth, CGRectGetMaxX(bounds) - CGRectGetMaxX(picture));
    if (leftWidth <= 0.5 && rightWidth <= 0.5) return result;
    result.LeftPanel = CGRectMake(CGRectGetMinX(picture) - leftWidth, CGRectGetMinY(picture), leftWidth, height);
    result.RightPanel = CGRectMake(CGRectGetMaxX(picture), CGRectGetMinY(picture), rightWidth, height);
    result.LeftImage = CGRectMake(leftWidth - artWidth, 0, artWidth, height);
    result.RightImage = CGRectMake(0, 0, artWidth, height);
    result.Visible = true;
    return result;
}

#endif
