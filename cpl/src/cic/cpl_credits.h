/* The names on the Credits page, one text in the order shown (UTF-8): the ones the install menu shows while it runs.
 * Its own list is kBg in com/instmenu/src/instmenu.c, stored encoded, so no name is found there with grep; bg() decodes
 * it. Keep the two in step, but for szymon020, here with the full name too on purpose (the install menu's font has no
 * accents). A name is a line here, with the ", " before it.
 * The page shows nine lines and does not scroll, and these names fill it: what is on a tenth is not shown. Look at the
 * page after a change here. */
#ifndef CPL_CREDITS_H
#define CPL_CREDITS_H

static const char kCplCreditNames[] =
    "jmalm"
    ", 0lfu"
    ", antoniovazquezblanco"
    ", as4"
    ", cars-done"
    ", ChadS24"
    ", dertechnikfrea"
    ", DotRhAM"
    ", DutchE91"
    ", frvnzz"
    ", FullBashes"
    ", gozmanyoni"
    ", Hashmi92"
    ", iCstyleVale"
    ", Jamesgames323"
    ", K2xan"
    ", kpyszkowski"
    ", m-zeb"
    ", patrus28"
    ", scrypt_tokens"
    ", Skluks"
    ", Smart-Zeppelin"
    ", Szymon Orzeł (szymon020)"
    ", ubis"
    ", Wozzify"
    ", z4e89-cic";

/* CPPlugin.so's sh_ui sends at most 399 characters. */
typedef char cpl_credits_fit[sizeof kCplCreditNames <= 400 ? 1 : -1];

#endif
