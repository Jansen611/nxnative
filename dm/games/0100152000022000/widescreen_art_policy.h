#ifndef DM_GAME_WIDESCREEN_ART_POLICY_H
#define DM_GAME_WIDESCREEN_ART_POLICY_H

#include <stdint.h>

#define DM_GAME_WIDESCREEN_ART 1
#define DM_GAME_SCENE_TAGS_BUILD "158c0c7399aabd7bf83795c2ef3484c7"
#define DM_GAME_WIDESCREEN_ART_UPDATE_HZ 30

typedef enum {
    DM_GAME_ART_NONE,
    DM_GAME_ART_FIRST,
    DM_GAME_ART_SECOND,
    DM_GAME_ART_SOLID,
} DmGameArtwork;

typedef struct {
    double ConfirmationTime;
    int ConfirmationSeen;
} DmGameArtworkState;

// Select this game's side artwork from its sampled UI tags and camera aspect.
static inline DmGameArtwork DmGameArtworkSelect(DmGameArtworkState *state, int available, uint32_t tags, float aspect, double now) {
    const uint32_t MAIN_TAGS = 0x201;
    const uint32_t BLUE_TAGS = 0x1c06;
    const uint32_t CONFIRMATION = 0x1020;
    const double LOADING_LIMIT_SECONDS = 30.0;
    if (!state) return DM_GAME_ART_NONE;
    if (!available || !(now >= 0) || aspect != 0) {
        state->ConfirmationSeen = 0;
        return DM_GAME_ART_NONE;
    }
    if (tags == CONFIRMATION) {
        state->ConfirmationSeen = 1;
        state->ConfirmationTime = now;
        return DM_GAME_ART_SECOND;
    }
    if (tags) {
        state->ConfirmationSeen = 0;
        if (!(tags & ~MAIN_TAGS)) return DM_GAME_ART_FIRST;
        if (!(tags & ~BLUE_TAGS)) return DM_GAME_ART_SECOND;
        return DM_GAME_ART_NONE;
    }
    if (state->ConfirmationSeen && now >= state->ConfirmationTime &&
        now - state->ConfirmationTime <= LOADING_LIMIT_SECONDS) return DM_GAME_ART_SOLID;
    state->ConfirmationSeen = 0;
    return DM_GAME_ART_NONE;
}

#endif