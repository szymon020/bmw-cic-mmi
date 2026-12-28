/* The names on the Credits page, one text in the order shown (UTF-8), cut into rows: the ones the install menu shows
 * while it runs. Its own list is kBg in com/instmenu/src/instmenu.c, stored encoded, so no name is found there with
 * grep; bg() decodes it. Keep the two in step, but for szymon020, here with the full name too on purpose (the install
 * menu's font has no accents).
 * Each row is a label of CPPlugin.xml's page 90 the knob stops at, so the page scrolls: a text in one wrapping label
 * does not, and what is below the screen cannot be read. Whole names, a row at most CPL_CREDITS_ROW characters, which
 * no row's width cuts; every row but the last ends in a comma. Another row needs its model and its label in the XML. */
#ifndef CPL_CREDITS_H
#define CPL_CREDITS_H

#define CPL_CREDITS_ROW 26

static const char *const kCplCreditRows[] = {
    "jmalm, 0lfu,",
    "antoniovazquezblanco, as4,",
    "cars-done, ChadS24,",
    "dertechnikfrea, DotRhAM,",
    "DutchE91, frvnzz,",
    "FullBashes, gozmanyoni,",
    "Hashmi92, iCstyleVale,",
    "Jamesgames323, K2xan,",
    "kpyszkowski, m-zeb,",
    "patrus28, scrypt_tokens,",
    "Skluks, Smart-Zeppelin,",
    "Szymon Orzeł (szymon020),",
    "ubis, Wozzify, z4e89-cic"
};
enum { CPL_CREDITS_ROWS = sizeof kCplCreditRows / sizeof kCplCreditRows[0] };

#endif
