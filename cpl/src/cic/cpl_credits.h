/* The names on the Credits page, a row each, in the order shown (UTF-8): the ones the install menu shows while it runs.
 * Its own list is kBg in com/instmenu/src/instmenu.c, stored encoded, so no name is found there with grep; bg() decodes
 * it. Keep the two in step, but for szymon020, here with the full name too on purpose (the install menu's font has no
 * accents). */
#ifndef CPL_CREDITS_H
#define CPL_CREDITS_H

static const char *const kCplCreditNames[] = {
    "jmalm",
    "0lfu",
    "as4",
    "cars-done",
    "ChadS24",
    "dertechnikfrea",
    "DutchE91",
    "frvnzz",
    "FullBashes",
    "Hashmi92",
    "Jamesgames323",
    "K2xan",
    "m-zeb",
    "patrus28",
    "scrypt_tokens",
    "SwissTemp",
    "Szymon Orzeł (szymon020)",
    "ubis",
    "z4e89-cic",
};

#endif
