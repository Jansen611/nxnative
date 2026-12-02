// Mario Kart 8 Deluxe 4.0.1: candidate menu artwork for a verified, current scene snapshot.
#ifndef DM_MARIOKART8_WIDESCREEN_SCENE_H
#define DM_MARIOKART8_WIDESCREEN_SCENE_H

#include <stdint.h>

typedef enum {
    DM_MK8_ART_NONE,
    DM_MK8_ART_MAIN,
    DM_MK8_ART_BLUE,
    DM_MK8_ART_LOADING,
} DmMk8Artwork;

enum {
    DM_MK8_TAG_TITLE_SELECT = 0x001,
    DM_MK8_TAG_CHARACTER = 0x002,
    DM_MK8_TAG_PARTS = 0x004,
    DM_MK8_TAG_RACE = 0x008,
    DM_MK8_TAG_RACE_TITLE = 0x010,
    DM_MK8_TAG_RACE_START = 0x020,
    DM_MK8_TAG_RACE_PAUSE = 0x040,
    DM_MK8_TAG_RACE_RESULT = 0x080,
    DM_MK8_TAG_EXTRA_RACE_VIEW = 0x100,
    DM_MK8_TAG_TITLE_TOP = 0x200,
    DM_MK8_TAG_MODE = 0x400,
    DM_MK8_TAG_CLASS = 0x800,
    DM_MK8_TAG_COURSE_GP = 0x1000,
};

// Request a wider camera only for a verified solo-race or solo-pause snapshot.
static inline int DmMk8ShouldWidenRace(uint32_t tags, int snapshotValid) {
    return snapshotValid && (tags == DM_MK8_TAG_RACE || tags == (DM_MK8_TAG_RACE | DM_MK8_TAG_RACE_PAUSE));
}

// Classify only after the caller verifies the build, full object list and frame association; a missing list of known tags is not proof of a scene.
static inline DmMk8Artwork DmMk8SelectArtwork(uint32_t tags, int snapshotValid, int loadingConfirmed) {
    const uint32_t MAIN_TAGS = DM_MK8_TAG_TITLE_SELECT | DM_MK8_TAG_TITLE_TOP;
    const uint32_t BLUE_TAGS = DM_MK8_TAG_CHARACTER | DM_MK8_TAG_PARTS | DM_MK8_TAG_MODE |
                               DM_MK8_TAG_CLASS | DM_MK8_TAG_COURSE_GP;
    if (!snapshotValid) return DM_MK8_ART_NONE;
    if (!tags) return loadingConfirmed ? DM_MK8_ART_LOADING : DM_MK8_ART_NONE;
    if (!(tags & ~MAIN_TAGS)) return DM_MK8_ART_MAIN;
    if (!(tags & ~BLUE_TAGS) || tags == (DM_MK8_TAG_COURSE_GP | DM_MK8_TAG_RACE_START)) return DM_MK8_ART_BLUE;
    return DM_MK8_ART_NONE;
}

#endif
