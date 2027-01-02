/* The "Mirroring format" page's choices: how wide a landscape iPhone's picture is when its screen is mirrored. The width is
 * the one the phone is offered (cicplay.c mirror_start): it fits its screen into a box that wide and 1040 high, and of a
 * landscape picture that comes out higher than the CIC's 480 rows the middle ones are shown (video_dsp.c). An upright one
 * is bounded by the 1040, so it is the same with every choice. No HmiMain calls in here. */
#ifndef CPL_MIRROR_FIT_H
#define CPL_MIRROR_FIT_H

enum { FIT_ORIGINAL = 0, FIT_WIDER = 1, FIT_FULL = 2, FIT_MODES = 3 };
static inline int fit_width(int fit) { return fit == FIT_FULL ? 1280 : fit == FIT_WIDER ? 1160 : 1040; }
/* CPL_MIRROR_FIT_TXT holds one of these words; no file, or something else in it: original. */
static inline const char* fit_word(int fit) { return fit == FIT_FULL ? "full\n" : fit == FIT_WIDER ? "wider\n" : "original\n"; }
static inline int fit_of(const char* text, int n) {
    for (int m = 0; m < FIT_MODES; ++m) {
        const char* w = fit_word(m); int i = 0;
        while (w[i] != '\n' && i < n && text[i] == w[i]) ++i;
        if (w[i] == '\n' && (i == n || text[i] == '\n' || text[i] == '\r' || text[i] == ' ')) return m;
    }
    return FIT_ORIGINAL;
}
#endif
