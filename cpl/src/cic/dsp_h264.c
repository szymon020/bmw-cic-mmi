/* H.264 helpers for the DSP video path; see dsp_h264.h. The Annex B scan and
 * the avcC layout follow libcicaa's aa_video.c (av_push). */
#include <string.h>

#include "dsp_h264.h"

/* libcicaa's startcode(): position of the next 00 00 01 or 00 00 00 01 at or
 * after i, its length in *prefix; n and *prefix = 0 if none. */
static size_t startcode(const uint8_t *p, size_t n, size_t i, size_t *prefix)
{
    for (; i + 2 < n; i++) {
        if (p[i] == 0 && p[i + 1] == 0) {
            if (p[i + 2] == 1) {
                *prefix = 3;
                return i;
            }
            if (i + 3 < n && p[i + 2] == 0 && p[i + 3] == 1) {
                *prefix = 4;
                return i;
            }
        }
    }
    *prefix = 0;
    return n;
}

static uint32_t be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | p[3];
}

/* One NAL unit of the access unit: 0 kept or dropped, -1 malformed. */
static int take_nal(const uint8_t *nal, size_t len, uint8_t *out, size_t cap, struct dsp_au *au)
{
    unsigned type;
    if (!len || (nal[0] & 0x80))
        return -1;
    type = nal[0] & 31u;
    if (type == 7 || type == 8) {
        if (type == 7 && !au->sps) {
            au->sps = nal;
            au->sps_len = len;
        } else if (type == 8 && !au->pps) {
            au->pps = nal;
            au->pps_len = len;
        }
        return 0;
    }
    if (type == 0 || type > 23) {
        au->dropped++;
        return 0;
    }
    if (au->out_len + 4 + len > cap)
        return -1;
    out[au->out_len++] = (uint8_t)(len >> 24);
    out[au->out_len++] = (uint8_t)(len >> 16);
    out[au->out_len++] = (uint8_t)(len >> 8);
    out[au->out_len++] = (uint8_t)len;
    memcpy(out + au->out_len, nal, len);
    au->out_len += len;
    au->nals++;
    if (len > au->max_nal)
        au->max_nal = (uint32_t)len;
    if (type >= 1 && type <= 5)
        au->vcl = 1;
    if (type == 5)
        au->idr = 1;
    return 0;
}

static int tiles_length4(const uint8_t *in, size_t len)
{
    size_t pos = 0;
    while (pos + 4 <= len) {
        uint32_t n = be32(in + pos);
        if (n == 0 || n > len - pos - 4)
            return 0;
        pos += 4 + n;
    }
    return pos == len;
}

int dsp_au_inspect_length4(const uint8_t *in, size_t len, struct dsp_au *au)
{
    size_t pos = 0;
    memset(au, 0, sizeof(*au));
    if (!in || len < 5)
        return -1;
    while (pos + 4 <= len) {
        uint32_t n = be32(in + pos);
        const uint8_t *nal;
        unsigned type;
        if (n == 0 || n > len - pos - 4)
            return -1;
        nal = in + pos + 4;
        if (nal[0] & 0x80)
            return -1;
        type = nal[0] & 31u;
        if (type == 7 || type == 8) {
            if (type == 7 && !au->sps) {
                au->sps = nal;
                au->sps_len = n;
            } else if (type == 8 && !au->pps) {
                au->pps = nal;
                au->pps_len = n;
            }
        } else if (type == 0 || type > 23) {
            au->dropped++;
        } else {
            au->out_len += 4u + n;
            au->nals++;
            if (n > au->max_nal)
                au->max_nal = n;
            if (type >= 1 && type <= 5)
                au->vcl = 1;
            if (type == 5)
                au->idr = 1;
        }
        pos += 4u + n;
    }
    if (pos != len)
        return -1;
    au->passthrough = (au->out_len == len && au->dropped == 0 && !au->sps && !au->pps);
    return 0;
}

int dsp_au_filter_length4(const uint8_t *in, size_t len, uint8_t *out, size_t cap, struct dsp_au *au)
{
    size_t pos;
    memset(au, 0, sizeof(*au));
    if (!in || len < 5 || !tiles_length4(in, len))
        return -1;
    for (pos = 0; pos < len;) {
        uint32_t n = be32(in + pos);
        if (take_nal(in + pos + 4, n, out, cap, au))
            return -1;
        pos += 4u + n;
    }
    return 0;
}

int dsp_au_to_length4(const uint8_t *in, size_t len, uint8_t *out, size_t cap, struct dsp_au *au)
{
    size_t pos, prefix, j;
    memset(au, 0, sizeof(*au));
    if (!in || !len)
        return -1;
    pos = startcode(in, len, 0, &prefix);
    if (pos == len) {
        if (!tiles_length4(in, len))
            return -1;
        for (pos = 0; pos < len;) {
            uint32_t n = be32(in + pos);
            if (take_nal(in + pos + 4, n, out, cap, au))
                return -1;
            pos += 4 + n;
        }
        return 0;
    }
    for (j = 0; j < pos; j++)
        if (in[j])
            return -1;          /* garbage before the first start code */
    while (pos < len) {
        size_t begin = pos + prefix, np, next = startcode(in, len, begin, &np), n = next - begin;
        while (n && in[begin + n - 1] == 0)
            n--;                /* trailing_zero_8bits */
        if (take_nal(in + begin, n, out, cap, au))
            return -1;
        pos = next;
        prefix = np;
    }
    return 0;
}

int dsp_avcc_parse(const uint8_t *rec, size_t len, const uint8_t **sps, size_t *sps_len,
                   const uint8_t **pps, size_t *pps_len, unsigned *n_sps, unsigned *n_pps)
{
    size_t o = 6;
    unsigned i, ns, np;
    *sps = *pps = NULL;
    *sps_len = *pps_len = 0;
    if (len < 7 || rec[0] != 1)
        return -1;
    ns = rec[5] & 31u;
    for (i = 0; i < ns; i++) {
        size_t n;
        if (o + 2 > len)
            return -1;
        n = ((size_t)rec[o] << 8) | rec[o + 1];
        if (!n || o + 2 + n > len)
            return -1;
        if (!*sps) {
            *sps = rec + o + 2;
            *sps_len = n;
        }
        o += 2 + n;
    }
    if (o + 1 > len)
        return -1;
    np = rec[o++];
    for (i = 0; i < np; i++) {
        size_t n;
        if (o + 2 > len)
            return -1;
        n = ((size_t)rec[o] << 8) | rec[o + 1];
        if (!n || o + 2 + n > len)
            return -1;
        if (!*pps) {
            *pps = rec + o + 2;
            *pps_len = n;
        }
        o += 2 + n;
    }
    if (n_sps)
        *n_sps = ns;
    if (n_pps)
        *n_pps = np;
    if (!*sps || !*pps || *sps_len < 4 || ((*sps)[0] & 31u) != 7 || ((*pps)[0] & 31u) != 8)
        return -1;
    return 0;
}

size_t dsp_avcc_build(const uint8_t *sps, size_t sps_len, const uint8_t *pps, size_t pps_len,
                      uint8_t *out, size_t cap)
{
    size_t n = 11 + sps_len + pps_len;
    if (sps_len < 4 || !pps_len || sps_len > 0xffff || pps_len > 0xffff || n > cap)
        return 0;
    out[0] = 1;
    memcpy(out + 1, sps + 1, 3);
    out[4] = 0xff;
    out[5] = 0xe1;
    out[6] = (uint8_t)(sps_len >> 8);
    out[7] = (uint8_t)sps_len;
    memcpy(out + 8, sps, sps_len);
    out[8 + sps_len] = 1;
    out[9 + sps_len] = (uint8_t)(pps_len >> 8);
    out[10 + sps_len] = (uint8_t)pps_len;
    memcpy(out + 11 + sps_len, pps, pps_len);
    return n;
}

/* ---- bit reader over the RBSP (emulation prevention bytes removed) ---- */
struct bits {
    uint8_t b[256];
    size_t n, pos; /* n bytes, pos in bits */
    int err;
};

static void bits_init(struct bits *r, const uint8_t *nal, size_t len)
{
    size_t i, zeros = 0;
    memset(r, 0, sizeof(*r));
    for (i = 1; i < len && r->n < sizeof(r->b); i++) { /* skip the NAL header */
        if (zeros >= 2 && nal[i] == 3) {
            zeros = 0;
            continue;
        }
        zeros = nal[i] ? 0 : zeros + 1;
        r->b[r->n++] = nal[i];
    }
}

static unsigned u1(struct bits *r)
{
    unsigned v;
    if (r->pos >= r->n * 8) {
        r->err = 1;
        return 0;
    }
    v = (r->b[r->pos >> 3] >> (7 - (r->pos & 7))) & 1u;
    r->pos++;
    return v;
}

static unsigned un(struct bits *r, int n)
{
    unsigned v = 0;
    while (n-- > 0)
        v = (v << 1) | u1(r);
    return v;
}

static unsigned ue(struct bits *r)
{
    int zeros = 0;
    while (!u1(r)) {
        if (r->err || ++zeros > 31) {
            r->err = 1;
            return 0;
        }
    }
    return zeros ? ((1u << zeros) - 1u + un(r, zeros)) : 0;
}

static int se(struct bits *r)
{
    unsigned k = ue(r);
    return (k & 1) ? (int)((k + 1) / 2) : -(int)(k / 2);
}

static void scaling_list(struct bits *r, int size)
{
    int last = 8, next = 8, j;
    for (j = 0; j < size && !r->err; j++) {
        if (next)
            next = (int)(((unsigned)last + (unsigned)se(r) + 256u) & 255u);
        last = next ? next : last;
    }
}

int dsp_sps_parse(const uint8_t *nal, size_t len, struct dsp_sps *s)
{
    struct bits r;
    unsigned i, crop_l = 0, crop_r = 0, crop_t = 0, crop_b = 0, sub_w, sub_h;
    memset(s, 0, sizeof(*s));
    if (len < 4 || (nal[0] & 31u) != 7)
        return -1;
    bits_init(&r, nal, len);
    s->profile_idc = un(&r, 8);
    s->constraint_flags = un(&r, 8);
    s->level_idc = un(&r, 8);
    (void)ue(&r); /* seq_parameter_set_id */
    s->chroma_format_idc = 1;
    s->bit_depth_luma = s->bit_depth_chroma = 8;
    switch (s->profile_idc) {
    case 100: case 110: case 122: case 244: case 44: case 83: case 86:
    case 118: case 128: case 138: case 139: case 134: case 135:
        s->chroma_format_idc = ue(&r);
        if (s->chroma_format_idc == 3)
            (void)u1(&r); /* separate_colour_plane_flag */
        s->bit_depth_luma = 8 + ue(&r);
        s->bit_depth_chroma = 8 + ue(&r);
        (void)u1(&r); /* qpprime_y_zero_transform_bypass_flag */
        if (u1(&r)) { /* seq_scaling_matrix_present_flag */
            for (i = 0; i < (s->chroma_format_idc != 3 ? 8u : 12u); i++)
                if (u1(&r))
                    scaling_list(&r, i < 6 ? 16 : 64);
        }
        break;
    default:
        break;
    }
    (void)ue(&r); /* log2_max_frame_num_minus4 */
    s->poc_type = ue(&r);
    if (s->poc_type == 0) {
        (void)ue(&r);
    } else if (s->poc_type == 1) {
        unsigned cycle;
        (void)u1(&r);
        (void)se(&r);
        (void)se(&r);
        cycle = ue(&r);
        for (i = 0; i < cycle && i < 256 && !r.err; i++)
            (void)se(&r);
    }
    s->max_num_ref_frames = ue(&r);
    (void)u1(&r); /* gaps_in_frame_num_value_allowed_flag */
    s->width_mbs = ue(&r) + 1;
    s->height_mbs = ue(&r) + 1; /* map units for now */
    s->frame_mbs_only = u1(&r);
    if (!s->frame_mbs_only)
        (void)u1(&r); /* mb_adaptive_frame_field_flag */
    s->height_mbs *= 2 - s->frame_mbs_only;
    (void)u1(&r); /* direct_8x8_inference_flag */
    s->crop_at = (unsigned)r.pos;
    if (u1(&r)) {
        s->crop[0] = crop_l = ue(&r);
        s->crop[1] = crop_r = ue(&r);
        s->crop[2] = crop_t = ue(&r);
        s->crop[3] = crop_b = ue(&r);
    }
    s->crop_end = (unsigned)r.pos;
    if (r.err)
        return -1;
    sub_w = s->chroma_format_idc == 1 || s->chroma_format_idc == 2 ? 2 : 1;
    sub_h = s->chroma_format_idc == 1 ? 2 : 1;
    if (s->chroma_format_idc == 0)
        sub_w = sub_h = 1;
    sub_h *= 2 - s->frame_mbs_only;
    s->width = s->width_mbs * 16;
    s->height = s->height_mbs * 16;
    if (sub_w * (crop_l + crop_r) < s->width)
        s->width -= sub_w * (crop_l + crop_r);
    if (sub_h * (crop_t + crop_b) < s->height)
        s->height -= sub_h * (crop_t + crop_b);
    return 0;
}

/* ---- bit writer: a NAL unit's payload, with its emulation prevention bytes ---- */
struct bitw {
    uint8_t *p;
    size_t n, cap;
    unsigned acc, bits, zeros;
    int err;
};

static void w1(struct bitw *w, unsigned v)
{
    w->acc = (w->acc << 1) | (v & 1u);
    if (++w->bits < 8)
        return;
    if (w->n + 2 > w->cap) {
        w->err = 1;
    } else {
        if (w->zeros >= 2 && w->acc <= 3) {
            w->p[w->n++] = 3;
            w->zeros = 0;
        }
        w->p[w->n++] = (uint8_t)w->acc;
        w->zeros = w->acc ? 0 : w->zeros + 1;
    }
    w->acc = w->bits = 0;
}

static void wue(struct bitw *w, unsigned v)
{
    int n = 0, i;
    for (v++; v >> n > 1; n++)
        w1(w, 0);
    for (i = n; i >= 0; i--)
        w1(w, v >> i);
}

size_t dsp_sps_middle(const uint8_t *nal, size_t len, unsigned rows, uint8_t *out, size_t cap, const char **why)
{
    struct dsp_sps s;
    struct bits r;
    struct bitw w;
    size_t end;
    unsigned cut;
    *why = "not parsed";
    if (len > sizeof(r.b) || dsp_sps_parse(nal, len, &s))
        return 0;
    bits_init(&r, nal, len);
    for (end = r.n * 8; end && !(r.b[(end - 1) >> 3] >> (7 - ((end - 1) & 7)) & 1); end--)
        ;                       /* up to and with rbsp_stop_one_bit */
    if (end < s.crop_end + 2)   /* the VUI flag and the stop bit at least */
        return 0;
    *why = "not 8-bit 4:2:0 progressive";
    if (s.chroma_format_idc != 1 || s.bit_depth_luma != 8 || s.bit_depth_chroma != 8 || !s.frame_mbs_only)
        return 0;
    *why = "cropped by the phone";
    if (s.crop[0] || s.crop[2] || s.width != s.width_mbs * 16 - 2 * s.crop[1] ||
        s.height != s.height_mbs * 16 - 2 * s.crop[3])
        return 0;
    *why = "upright";
    if (s.height > s.width)
        return 0;
    *why = "not too high";
    if (s.height <= rows || ((s.height - rows) & 1))
        return 0;
    *why = "no room";
    if (!cap)
        return 0;
    cut = (s.height - rows) / 2;
    memset(&w, 0, sizeof(w));
    w.p = out;
    w.cap = cap;
    w.p[w.n++] = nal[0];
    for (r.pos = 0; r.pos < s.crop_at;)
        w1(&w, u1(&r));
    w1(&w, 1);
    wue(&w, 0);
    wue(&w, s.crop[1]);
    wue(&w, cut / 2);
    wue(&w, s.crop[3] + cut - cut / 2);
    for (r.pos = s.crop_end; r.pos < end;)
        w1(&w, u1(&r));
    while (w.bits)
        w1(&w, 0);
    return w.err ? 0 : w.n;
}

int dsp_pps_cabac(const uint8_t *nal, size_t len)
{
    struct bits r;
    unsigned v;
    if (len < 2 || (nal[0] & 31u) != 8)
        return -1;
    bits_init(&r, nal, len);
    (void)ue(&r); /* pic_parameter_set_id */
    (void)ue(&r); /* seq_parameter_set_id */
    v = u1(&r);
    return r.err ? -1 : (int)v;
}
