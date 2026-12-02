// Experimental Mario Kart 8 Deluxe 4.0.1 menu art; UI tags are not frame-synchronised.
#ifndef DM_WIDESCREEN_ART_PROTOTYPE_H
#define DM_WIDESCREEN_ART_PROTOTYPE_H

#include <stdint.h>

typedef enum {
    DM_MK8_PROTOTYPE_NONE,
    DM_MK8_PROTOTYPE_MAIN,
    DM_MK8_PROTOTYPE_BLUE,
    DM_MK8_PROTOTYPE_LOADING,
} DmMk8PrototypeArtwork;

typedef struct {
    double ConfirmationTime;
    int ConfirmationSeen;
} DmMk8PrototypeState;

// Classify candidate tags only for the explicitly requested experimental iPhone build.
static inline DmMk8PrototypeArtwork DmMk8PrototypeSelect(DmMk8PrototypeState *state, int available, uint32_t tags, float aspect, double now) {
    const uint32_t MAIN_TAGS = 0x201;
    const uint32_t BLUE_TAGS = 0x1c06;
    const uint32_t CONFIRMATION = 0x1020;
    const double LOADING_LIMIT_SECONDS = 15.0;
    if (!state) return DM_MK8_PROTOTYPE_NONE;
    if (!available || !(now >= 0) || aspect != 0) {
        state->ConfirmationSeen = 0;
        return DM_MK8_PROTOTYPE_NONE;
    }
    if (tags == CONFIRMATION) {
        state->ConfirmationSeen = 1;
        state->ConfirmationTime = now;
        return DM_MK8_PROTOTYPE_BLUE;
    }
    if (tags) {
        state->ConfirmationSeen = 0;
        if (!(tags & ~MAIN_TAGS)) return DM_MK8_PROTOTYPE_MAIN;
        if (!(tags & ~BLUE_TAGS)) return DM_MK8_PROTOTYPE_BLUE;
        return DM_MK8_PROTOTYPE_NONE;
    }
    if (state->ConfirmationSeen && now >= state->ConfirmationTime &&
        now - state->ConfirmationTime <= LOADING_LIMIT_SECONDS) return DM_MK8_PROTOTYPE_LOADING;
    state->ConfirmationSeen = 0;
    return DM_MK8_PROTOTYPE_NONE;
}

#endif
