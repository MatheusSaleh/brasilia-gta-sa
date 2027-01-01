/* Brasilia.asi: completa o mod na máquina do jogador, com arquivos do GTA dele, antes de o jogo ler o mapa.
 *
 * O Mod Loader carrega este plugin ao abrir o jogo. Na primeira vez (ou se o mod ou o gta3.img mudarem) ele:
 *   1. confere a versão do jogo e o fastman92 limit adjuster e, com a permissão do jogador, acerta o .ini dele;
 *   2. monta texturas, carros parados distantes, rotas e radar de San Andreas dentro de models/ilha.img;
 *   3. grava water.dat, object.dat, ROADBLOX.DAT (no Eagle, default.dat) e três .ide inteiros na pasta do mod. O Mod Loader apaga do jogo as linhas
 *      que faltarem no arquivo de um mod, por isso não dá para distribuir só as novas.
 * Em toda abertura, aplica na memória os remendos do executável, por assinatura.
 *
 * A versão para o Project Eagle (docs/PROJECT-EAGLE.md) usa este mesmo código: o mapa dele já vem num mundo de 48 km, com as rotas e o
 * radar prontos e os modelos espalhados por vários IMGs. brasilia.dat diz em que mundo estamos ("mundo").
 *
 * Só escreve na própria pasta e, com permissão, no .ini do limit adjuster. O que fazer vem de brasilia.dat, gerado por
 * conversor/modloader.py. O resultado tem de ser igual ao de conversor/instalar_ilha.py: conversor/validar_modloader.py compara
 * os dois, com este mesmo código compilado como programa (-DPROGRAMA). Formatos em docs/GTA-MOTOR.md e docs/ILHA.md. */
#include <windows.h>
#include <ctype.h>
#include <math.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
#define MUNDO 24000               /* como em instalar_ilha.py */
#define NA (MUNDO / 750)          /* blocos de rota por lado */
#define NR (MUNDO / 500)          /* blocos de radar por lado */
#define SETOR 2048
#define VERSAO_RW 0x1803FFFF

/* --- falhas e memória -------------------------------------------------------------------------------------------------- */
static wchar_t pasta[MAX_PATH], jogo[MAX_PATH];  /* absolutas, com barra no fim: o Mod Loader desvia caminhos relativos para a pasta do mod */
static FILE *registro;
static jmp_buf saida; static char motivo[400];
static void anota(const char *f, ...) { va_list a; if (!registro) return; va_start(a, f); vfprintf(registro, f, a); va_end(a); fputc('\n', registro); fflush(registro); }
static void falha(const char *f, ...) { va_list a; va_start(a, f); vsnprintf(motivo, sizeof motivo, f, a); va_end(a); longjmp(saida, 1); }
static void *pega(size_t n) { void *p = calloc(1, n ? n : 1); if (!p) falha("memória insuficiente"); return p; }

typedef struct { u8 *p; size_t n, cabe; } Buf;
static void poe(Buf *b, const void *d, size_t n) {
    if (b->n + n > b->cabe) { b->cabe = (b->n + n) * 2 + 256; b->p = realloc(b->p, b->cabe); if (!b->p) falha("memória insuficiente"); }
    if (n) { if (d) memcpy(b->p + b->n, d, n); else memset(b->p + b->n, 0, n); }
    b->n += n;
}
static void p8(Buf *b, int v) { u8 x = (u8)v; poe(b, &x, 1); }
static void p16(Buf *b, int v) { u16 x = (u16)v; poe(b, &x, 2); }
static void p32(Buf *b, u32 v) { poe(b, &v, 4); }
static void pf(Buf *b, double v) { float x = (float)v; poe(b, &x, 4); }
static void junta(Buf *b, Buf *c) { poe(b, c->p, c->n); free(c->p); memset(c, 0, sizeof *c); }
/* leitura conferida: arquivo estragado ou de outro formato vira falha, não queda */
static const u8 *em(const Buf *b, size_t o, size_t n) { if (o > b->n || n > b->n - o) falha("arquivo do jogo menor que o esperado"); return b->p + o; }
static u16 r16(const Buf *b, size_t o) { u16 v; memcpy(&v, em(b, o, 2), 2); return v; }
static u32 r32(const Buf *b, size_t o) { u32 v; memcpy(&v, em(b, o, 4), 4); return v; }
static double rf(const Buf *b, size_t o) { float v; memcpy(&v, em(b, o, 4), 4); return v; }

/* --- arquivos ---------------------------------------------------------------------------------------------------------- */
static void caminho(wchar_t *d, const wchar_t *base, const char *nome) {
    size_t n = wcslen(base); if (n + strlen(nome) >= MAX_PATH) falha("caminho longo demais");
    wcscpy(d, base); for (d += n; (*d = (u8)*nome); d++, nome++) if (*d == '/') *d = '\\';
}
static FILE *abre(const wchar_t *base, const char *nome, const wchar_t *modo) { wchar_t c[MAX_PATH]; caminho(c, base, nome); return _wfopen(c, modo); }
static Buf le(const wchar_t *base, const char *nome) {
    FILE *f = abre(base, nome, L"rb"); Buf b = {0}; if (!f) falha("não consegui ler %s", nome);
    fseek(f, 0, SEEK_END); b.n = ftell(f); rewind(f); b.p = pega(b.n + 1); if (fread(b.p, 1, b.n, f) != b.n) falha("não consegui ler %s", nome);
    fclose(f); return b;
}
static void sem_permissao(const char *nome) { falha("não consegui gravar %s. Se o jogo está em Arquivos de Programas, mova-o para outra pasta ou abra-o como administrador", nome); }
static void grava(const wchar_t *base, const char *nome, const Buf *b) {
    FILE *f = abre(base, nome, L"wb"); if (!f) sem_permissao(nome);
    int ok = fwrite(b->p, 1, b->n, f) == b->n; if (fclose(f) || !ok) falha("não consegui gravar %s. O disco está cheio?", nome);
}
/* linhas de um texto, sem o fim de linha; o texto é cortado no lugar */
typedef struct { char **l; int n; } Linhas;
static Linhas linhas(Buf *b) {
    Linhas r = {0}; int cabe = 0; char *p = (char *)b->p, *fim = p + b->n;  /* le() deixa um zero depois do fim */
    while (p < fim) {
        if (r.n == cabe) { cabe = cabe * 2 + 64; r.l = realloc(r.l, cabe * sizeof *r.l); if (!r.l) falha("memória insuficiente"); }
        r.l[r.n++] = p; char *q = memchr(p, '\n', fim - p); if (!q) break;
        *q = 0; if (q > p && q[-1] == '\r') q[-1] = 0; p = q + 1;
    }
    return r;
}
static void linha(Buf *b, const char *s) { poe(b, s, strlen(s)); poe(b, "\r\n", 2); }

typedef struct { u32 pos; u16 tam, zero; char nome[24]; } Entrada;
typedef struct { FILE *f; Entrada *e; u32 n; u32 *ordem; } Img;
static Img *ordenando;
static int por_nome(const void *a, const void *b) { return _strnicmp(ordenando->e[*(u32 *)a].nome, ordenando->e[*(u32 *)b].nome, 24); }
static Img abre_img(const wchar_t *base, const char *nome, const wchar_t *modo) {
    Img i = {0}; char v[4]; i.f = abre(base, nome, modo); if (!i.f) { if (wcschr(modo, '+')) sem_permissao(nome); falha("não consegui abrir %s", nome); }
    if (fread(v, 1, 4, i.f) != 4 || memcmp(v, "VER2", 4) || fread(&i.n, 4, 1, i.f) != 1 || i.n > 200000) falha("%s não é um IMG do San Andreas", nome);
    i.e = pega(i.n * sizeof *i.e); if (fread(i.e, sizeof *i.e, i.n, i.f) != i.n) falha("%s está incompleto", nome);
    i.ordem = pega(i.n * 4); for (u32 k = 0; k < i.n; k++) i.ordem[k] = k;
    ordenando = &i; qsort(i.ordem, i.n, 4, por_nome); return i;
}
static Entrada *acha(Img *i, const char *nome) {
    int a = 0, b = (int)i->n - 1;
    while (a <= b) { int m = (a + b) / 2, c = _strnicmp(nome, i->e[i->ordem[m]].nome, 24); if (!c) return &i->e[i->ordem[m]]; if (c < 0) b = m - 1; else a = m + 1; }
    return 0;
}
static int tira(Img *i, const char *nome, Buf *b) {
    Entrada *e = acha(i, nome); memset(b, 0, sizeof *b); if (!e) return 0;
    b->n = (size_t)e->tam * SETOR; b->p = pega(b->n); if (_fseeki64(i->f, (long long)e->pos * SETOR, SEEK_SET) || fread(b->p, 1, b->n, i->f) != b->n) falha("%s está incompleto no jogo", nome);
    return 1;
}

/* --- blocos RenderWare ------------------------------------------------------------------------------------------------- */
typedef struct { u32 tipo; size_t o, n; } Bloco;  /* o: início dos dados */
static int proximo(const Buf *b, size_t *o, size_t fim, Bloco *r) {
    if (fim > b->n) fim = b->n;
    if (*o + 12 > fim) return 0;
    r->tipo = r32(b, *o); r->n = r32(b, *o + 4); r->o = *o + 12; if (!r->tipo) return 0;
    if (r->n > b->n - r->o) falha("bloco RenderWare maior que o arquivo");
    *o = r->o + r->n; return 1;
}
static int filho(const Buf *b, Bloco p, u32 tipo, int qual, Bloco *r) { size_t o = p.o; while (proximo(b, &o, p.o + p.n, r)) if (r->tipo == tipo && !qual--) return 1; return 0; }
static void bloco(Buf *s, u32 tipo, Buf *d) { p32(s, tipo); p32(s, (u32)d->n); p32(s, VERSAO_RW); junta(s, d); }
static void vazio(Buf *s) { Buf b = {0}; bloco(s, 3, &b); }
static void minusculo(char *d, const u8 *s, size_t n, size_t cabe) { size_t i = 0; for (; i < n && i + 1 < cabe && s[i]; i++) d[i] = (char)tolower(s[i]); d[i] = 0; }

/* --- texturas ---------------------------------------------------------------------------------------------------------- */
typedef struct { u8 c[4]; } Cor;
static void cores(int c0, int c1, int r[4][3]) {
    int a[3] = {(c0 >> 11) * 255 / 31, (c0 >> 5 & 63) * 255 / 63, (c0 & 31) * 255 / 31}, b[3] = {(c1 >> 11) * 255 / 31, (c1 >> 5 & 63) * 255 / 63, (c1 & 31) * 255 / 31};
    for (int k = 0; k < 3; k++) { r[0][k] = a[k]; r[1][k] = b[k]; if (c0 > c1) { r[2][k] = (2 * a[k] + b[k]) / 3; r[3][k] = (a[k] + 2 * b[k]) / 3; } else { r[2][k] = (a[k] + b[k]) / 2; r[3][k] = 0; } }
}
static Cor *abre_dxt(const u8 *d, int w, int h, int dxt3) {
    Cor *im = pega((size_t)w * h * 4); int t = dxt3 ? 16 : 8;
    for (int n = 0; n < w * h / 16; n++) {
        const u8 *q = d + (size_t)n * t; u64 a = ~0ull; u16 c0, c1; u32 i; int c[4][3]; if (dxt3) memcpy(&a, q, 8);
        memcpy(&c0, q + t - 8, 2); memcpy(&c1, q + t - 6, 2); memcpy(&i, q + t - 4, 4); cores(dxt3 && c0 < c1 + 1 ? c1 + 1 : c0, c1, c); int x = n % (w / 4) * 4, y = n / (w / 4) * 4;
        for (int k = 0; k < 16; k++) { Cor *p = &im[(y + k / 4) * w + x + k % 4]; for (int j = 0; j < 3; j++) p->c[j] = (u8)c[i >> 2 * k & 3][j]; p->c[3] = (u8)((a >> 4 * k & 15) * 17); }
    }
    return im;
}
static int c565(const Cor *p) { return (p->c[0] * 31 + 127) / 255 << 11 | (p->c[1] * 63 + 127) / 255 << 5 | (p->c[2] * 31 + 127) / 255; }
static void fecha_dxt(Buf *s, const Cor *im, int w, int h, int dxt3) {  /* em cada bloco, as pontas são o ponto mais escuro e o mais claro */
    p32(s, (u32)(w * h / (dxt3 ? 1 : 2)));
    for (int y = 0; y < h; y += 4) for (int x = 0; x < w; x += 4) {
        const Cor *b[16], *lo = 0, *hi = 0; int l0 = 0, l1 = 0; u64 a = 0; u32 i = 0;
        for (int k = 0; k < 16; k++) {
            b[k] = &im[(y + k / 4) * w + x + k % 4]; int luz = b[k]->c[0] * 3 + b[k]->c[1] * 6 + b[k]->c[2]; a |= (u64)((b[k]->c[3] + 8) / 17) << 4 * k;
            if (!lo || luz < l0) { lo = b[k]; l0 = luz; } if (!hi || luz > l1) { hi = b[k]; l1 = luz; }
        }
        if (dxt3) poe(s, &a, 8);
        int c1 = c565(lo), c0 = c565(hi); if (c1 > c0) { int t = c0; c0 = c1; c1 = t; }
        if (c0 != c1) {
            int q[4][3]; cores(c0, c1, q);
            for (int k = 0; k < 16; k++) { int m = 0, melhor = 1 << 30; for (int j = 0; j < 4; j++) { int e = 0; for (int v = 0; v < 3; v++) e += (q[j][v] - b[k]->c[v]) * (q[j][v] - b[k]->c[v]); if (e < melhor) { melhor = e; m = j; } } i |= (u32)m << 2 * k; }
        }
        p16(s, c0); p16(s, c1); p32(s, i);
    }
}
/* refaz uma textura do jogo com todos os mipmaps (muitas vêm com um nível só e cintilariam ao longe). t: bloco 0x15 do TXD */
static void textura(Buf *s, const Buf *b, Bloco t, const char *nome) {
    size_t c = t.o + 12; u32 fmt = r32(b, c + 72); u8 fcc[4]; memcpy(fcc, em(b, c + 76, 4), 4); int w = r16(b, c + 80), h = r16(b, c + 82), bits = *em(b, c + 84, 1), nv = *em(b, c + 85, 1), tipo = *em(b, c + 86, 1), fl = *em(b, c + 87, 1);
    int bruta = bits == 32 && (fcc[0] == 0x15 || fcc[0] == 0x16) && !fcc[1] && !fcc[2] && !fcc[3], d1 = !memcmp(fcc, "DXT1", 4), d3 = !memcmp(fcc, "DXT3", 4); size_t q = c + 88;
    Buf corpo = {0}, niveis = {0}, nativa = {0}; int feitos = 0; Cor *im = 0;
    if (r32(b, c) != 9 || !(bruta || d1 || d3) || !w || !h || w % 4 || h % 4 || !nv) {  /* formato de um mod do jogador: vai como está */
        anota("aviso: textura %s copiada sem refazer os mipmaps", nome); p32(s, 0x15); p32(s, (u32)t.n); p32(s, VERSAO_RW); poe(s, em(b, t.o, t.n), t.n); return;
    }
    if (bruta) {
        const u8 *d = em(b, q + 4, (size_t)w * h * 4); im = pega((size_t)w * h * 4); for (int k = 0; k < w * h; k++) im[k] = (Cor){{d[4 * k + 2], d[4 * k + 1], d[4 * k], 255}};
        fmt = 0x200; memcpy(fcc, "DXT1", 4); bits = 16; fl = 8; d3 = 0; fecha_dxt(&niveis, im, w, h, 0); feitos = 1;
    } else for (int k = 0; k < nv; k++) {
        u32 n = r32(b, q); const u8 *d = em(b, q + 4, n); q += 4 + n; if (!n) continue;
        p32(&niveis, n); poe(&niveis, d, n); feitos++;
        if (nv == 1) { if (n < (u32)(w * h / (d3 ? 1 : 2))) falha("textura %s incompleta", nome); im = abre_dxt(d, w, h, d3); }
    }
    if (im) for (int x = w, y = h; (x < y ? x : y) > 4 && !(x % 8 || y % 8);) {
        x /= 2; y /= 2; Cor *m = pega((size_t)x * y * 4);
        for (int j = 0; j < y; j++) for (int i = 0; i < x; i++) for (int k = 0; k < 4; k++) { const Cor *p = &im[2 * j * 2 * x + 2 * i]; m[j * x + i].c[k] = (u8)((p[0].c[k] + p[1].c[k] + p[2 * x].c[k] + p[2 * x + 1].c[k]) / 4); }
        free(im); im = m; fecha_dxt(&niveis, im, x, y, d3); feitos++;
    }
    free(im); char n32[64] = {0}; memcpy(n32, nome, strlen(nome) < 32 ? strlen(nome) : 31);
    p32(&corpo, 9); p32(&corpo, 0x1106); poe(&corpo, n32, 64); p32(&corpo, fmt | 0x8000); poe(&corpo, fcc, 4); p16(&corpo, w); p16(&corpo, h); p8(&corpo, bits); p8(&corpo, feitos); p8(&corpo, tipo); p8(&corpo, fl); junta(&corpo, &niveis);
    bloco(&nativa, 1, &corpo); vazio(&nativa); bloco(s, 0x15, &nativa);
}
static int textura_do_txd(const Buf *b, int *k, char *nome, Bloco *t) {  /* percorre as texturas de um TXD */
    size_t o = 0; Bloco d; if (!proximo(b, &o, b->n, &d) || d.tipo != 0x16) return 0;
    while (filho(b, d, 0x15, (*k)++, t)) { minusculo(nome, em(b, t->o + 20, 32), 32, 33); return 1; }
    return 0;
}
static Buf txd(Buf *texturas, int n) { Buf s = {0}, d = {0}, c = {0}; p16(&c, n); p16(&c, 2); bloco(&d, 1, &c); junta(&d, texturas); vazio(&d); bloco(&s, 0x16, &d); return s; }

/* --- o que fazer (brasilia.dat) ---------------------------------------------------------------------------------------- */
typedef struct { double x, y, z, g, sobe, lado; int m, c1, c2; } Vaga;
typedef struct { char *nome; double o[3]; Vaga *v; int n; } Grupo;
static struct {
    Linhas l; char *versao; u32 base;                /* setores do ilha.img como distribuído: o que se monta vem depois */
    int eagle; double furo[4]; int tem_furo;         /* furo: x0 y0 x1 y1 da ilha, a abrir no mar do jogo */
    char *(*tex)[2]; int ntex; struct { int id, vista; } *vis; int nvis;
    char **cai, **como; int ncai; char **agua; int nagua; struct { int id; char *nome; } *mod; int nmod; Grupo *g; int ng;
    struct { int exato, opcional; char *nome; long v; } *lim; int nlim;
} D;
#define MAIS(v, n) (v = realloc(v, ((n) + 1) * sizeof *v), v ? (void)0 : falha("memória insuficiente"), &v[(n)++])
static void instrucoes(void) {
    static Buf b; b = le(pasta, "brasilia.dat"); D.l = linhas(&b);
    for (int i = 0; i < D.l.n; i++) {
        char *c[11] = {0}, *p = D.l.l[i]; int n = 0; while (p && n < 11) { c[n++] = p; if ((p = strchr(p, '\t'))) *p++ = 0; }
        #define E(s, q) (!strcmp(c[0], s) && (n == (q) || (falha("brasilia.dat estragado na linha %d", i + 1), 0)))
        if (E("versao", 2)) D.versao = c[1];
        else if (E("base", 2)) D.base = strtoul(c[1], 0, 10);
        else if (E("textura", 3)) { char **t = *MAIS(D.tex, D.ntex); t[0] = c[1]; t[1] = c[2]; }
        else if (E("vista", 3)) { int k = D.nvis; MAIS(D.vis, D.nvis); D.vis[k].id = atoi(c[1]); D.vis[k].vista = atoi(c[2]); }
        else if (E("cai", 3)) { int k = D.ncai; *MAIS(D.cai, k) = c[1]; *MAIS(D.como, D.ncai) = c[2]; }
        else if (E("mundo", 3)) D.eagle = !strcmp(c[1], "eagle");
        else if (E("furo", 5)) { for (int k = 0; k < 4; k++) D.furo[k] = strtod(c[1 + k], 0); D.tem_furo = 1; }
        else if (E("agua", 2)) *MAIS(D.agua, D.nagua) = c[1];
        else if (E("carro", 3)) { int k = D.nmod; MAIS(D.mod, D.nmod); D.mod[k].id = atoi(c[1]); D.mod[k].nome = c[2]; }
        else if (E("grupo", 5)) { Grupo *g = MAIS(D.g, D.ng); memset(g, 0, sizeof *g); g->nome = c[1]; for (int k = 0; k < 3; k++) g->o[k] = strtod(c[2 + k], 0); }
        else if (E("vaga", 10) && D.ng) { Grupo *g = &D.g[D.ng - 1]; Vaga *v = MAIS(g->v, g->n); v->m = atoi(c[1]); v->x = strtod(c[2], 0); v->y = strtod(c[3], 0); v->z = strtod(c[4], 0); v->g = strtod(c[5], 0); v->sobe = strtod(c[6], 0); v->lado = strtod(c[7], 0); v->c1 = atoi(c[8]); v->c2 = atoi(c[9]); }
        else if (E("limite", 4)) { int k = D.nlim; MAIS(D.lim, D.nlim); D.lim[k].opcional = c[1][0] == 'o'; D.lim[k].exato = D.lim[k].opcional || c[1][0] == 'e'; D.lim[k].nome = c[2]; D.lim[k].v = atol(c[3]); }
        else if (*c[0]) falha("brasilia.dat: não conheço \"%s\"", c[0]);
    }
    if (!D.versao || !D.base || !D.ng) falha("brasilia.dat incompleto");
}

/* --- peças do ilha.img ------------------------------------------------------------------------------------------------- */
static Img il; static u32 livre; static int postas; static Entrada *ultima;
static void encaixa(const char *nome, Buf *b) {
    Entrada *e = acha(&il, nome); u32 t = (u32)((b->n + SETOR - 1) / SETOR); if (!e) falha("não há lugar para %s no ilha.img", nome);
    if (ultima && e != ultima + 1) falha("%s fora de ordem no ilha.img", nome); ultima = e;  /* o motor lê de uma vez vizinhos do índice, supondo que estejam em sequência no disco */
    if (t > 0xFFFF) falha("%s ficou grande demais", nome);
    poe(b, 0, (size_t)t * SETOR - b->n); if (fwrite(b->p, 1, b->n, il.f) != b->n) falha("não consegui gravar o mapa. O disco está cheio?");
    e->pos = livre; e->tam = (u16)t; livre += t; postas++; free(b->p); memset(b, 0, sizeof *b);
}
/* IMGs do jogo, na ordem de procura: o gta3.img e, no Project Eagle, que o deixa vazio, os do default.dat e do gta.dat */
#define FONTES 128
static Img fonte[FONTES]; static char *nome_fonte[FONTES]; static int nfontes;
static void acha_fontes(void) {
    static Buf b[2]; static const char *const lista[] = {"data/default.dat", "data/gta.dat"}; nome_fonte[nfontes++] = "models/gta3.img";
    for (int k = 0; D.eagle && k < 2; k++) {
        b[k] = le(jogo, lista[k]); Linhas l = linhas(&b[k]);
        for (int i = 0; i < l.n; i++) {
            char *p = l.l[i], *f; if (_strnicmp(p, "IMG ", 4)) continue;
            p += 4; while (isspace((u8)*p)) p++; f = p + strlen(p); while (f > p && isspace((u8)f[-1])) *--f = 0;
            wchar_t c[MAX_PATH]; caminho(c, jogo, p); if (GetFileAttributesW(c) == INVALID_FILE_ATTRIBUTES) continue;
            if (nfontes == FONTES) falha("o gta.dat tem IMGs demais"); nome_fonte[nfontes++] = p;
        }
    }
}
static int do_jogo(const char *nome, Buf *b) { for (int i = 0; i < nfontes; i++) if (tira(&fonte[i], nome, b)) return 1; return 0; }
static void texturas(void) {  /* bsbgta.txd: texturas do próprio jogo que os prédios usam */
    Buf s = {0}; int n = 0; char *feito = pega(D.ntex);
    for (int i = 0; i < D.ntex; i++) {
        if (feito[i]) continue;
        char arq[40], nome[33]; Buf b; Bloco t; int k = 0; snprintf(arq, sizeof arq, "%s.txd", D.tex[i][0]);
        if (do_jogo(arq, &b)) while (textura_do_txd(&b, &k, nome, &t)) for (int j = i; j < D.ntex; j++) if (!feito[j] && !strcmp(D.tex[j][0], D.tex[i][0]) && !strcmp(D.tex[j][1], nome)) { textura(&s, &b, t, nome); feito[j] = 1; n++; }
        for (int j = i; j < D.ntex; j++) if (!feito[j] && !strcmp(D.tex[j][0], D.tex[i][0])) { anota("aviso: falta a textura %s em %s", D.tex[j][1], arq); feito[j] = 1; }
        free(b.p);
    }
    if (!n) falha(D.eagle ? "os IMGs do Project Eagle não têm as texturas esperadas" : "o gta3.img não tem as texturas do jogo original"); s = txd(&s, n); encaixa("bsbgta.txd", &s); free(feito);
}

/* carros parados vistos de longe: o chassis_vlo de cada veículo, já na posição, com cor e luz nos vértices */
typedef struct { char tex[33]; int troca; int cor[3]; int nv, nt; double (*v)[8]; int (*t)[3]; } Parte;  /* troca: 1 e 2 são as cores da pintura */
typedef struct { Parte *p; int n; double alto; } Molde;
static double (*quadro)[12]; static int *pai, nquadros;
static void leva(int i, double *p, int direcao) {
    for (int voltas = 0; i >= 0; i = pai[i]) { if (i >= nquadros || voltas++ > nquadros) falha("modelo de veículo estragado"); double r[3], *m = quadro[i]; for (int c = 0; c < 3; c++) r[c] = (p[0] * m[c] + p[1] * m[3 + c] + p[2] * m[6 + c]) + (direcao ? 0 : m[9 + c]); memcpy(p, r, sizeof r); }
}
static const double ENCOLHE = .97;  /* o modelo parado fica por dentro do carro de verdade enquanto os dois aparecem juntos */
static Molde molde(const Buf *b, double raio) {
    Molde r = {0}; size_t o = 0; Bloco clump, lista, q, geos, geo = {0}, e, x, mats; char (*nome)[33]; int vlo = -1, roda = -1, achou = 0;
    do if (!proximo(b, &o, b->n, &clump)) falha("modelo de veículo sem clump"); while (clump.tipo != 0x10);
    if (!filho(b, clump, 0xE, 0, &lista) || !filho(b, lista, 1, 0, &q)) falha("modelo de veículo sem quadros");
    nquadros = (int)r32(b, q.o); em(b, q.o + 4, (size_t)nquadros * 56); if (nquadros <= 0 || nquadros > 1000) falha("modelo de veículo estragado");
    quadro = pega(nquadros * sizeof *quadro); pai = pega(nquadros * 4); nome = pega(nquadros * 33);
    for (int i = 0; i < nquadros; i++) {
        for (int k = 0; k < 12; k++) quadro[i][k] = rf(b, q.o + 4 + 56 * i + 4 * k); pai[i] = (int)r32(b, q.o + 52 + 56 * i);
        if (filho(b, lista, 3, i, &e) && filho(b, e, 0x253F2FE, 0, &x)) minusculo(nome[i], em(b, x.o, x.n), x.n, 33);
        if (!strcmp(nome[i], "wheel_lf_dummy") && roda < 0) roda = i;
    }
    if (roda < 0 || !filho(b, clump, 0x1A, 0, &geos)) falha("modelo de veículo sem rodas ou geometria");
    for (int k = 0; !achou && filho(b, clump, 0x14, k, &e); k++) { int f = (int)r32(b, e.o + 12), g = (int)r32(b, e.o + 16); if (f >= 0 && f < nquadros && !strcmp(nome[f], "chassis_vlo")) { vlo = f; achou = filho(b, geos, 0xF, g, &geo); if (!achou) break; } }
    if (!achou) falha("modelo de veículo sem a versão distante");
    size_t a = geo.o + 12, p; int fl = r16(b, a), uvs = *em(b, a + 2, 1), nt = (int)r32(b, a + 4), nv = (int)r32(b, a + 8); if (!uvs) uvs = fl & 0x80 ? 2 : fl & 4 ? 1 : 0;
    if (nt <= 0 || nv <= 0 || nt > 65535 || nv > 65535) falha("modelo de veículo estragado");
    size_t uv = p = a + 16 + (fl & 8 ? 4 * (size_t)nv : 0); p += 8 * (size_t)nv * uvs; size_t tri = p; p += 8 * (size_t)nt + 16; int tem_p = r32(b, p), tem_n = r32(b, p + 4); size_t pos = p + 8, nor = pos + 12 * (size_t)nv;
    if (!uvs || !tem_p || !tem_n) falha("modelo de veículo diferente do esperado");
    double (*P)[3] = pega(nv * sizeof *P), (*N)[3] = pega(nv * sizeof *N), lo = 1e9, hi = -1e9;
    for (int i = 0; i < nv; i++) { for (int k = 0; k < 3; k++) { P[i][k] = rf(b, pos + 12 * i + 4 * k); N[i][k] = rf(b, nor + 12 * i + 4 * k); } leva(vlo, P[i], 0); leva(vlo, N[i], 1); if (P[i][2] < lo) lo = P[i][2]; if (P[i][2] > hi) hi = P[i][2]; }
    double meio = (lo + hi) / 2; int *novo = pega(nv * 4); if (!filho(b, geo, 8, 0, &mats)) falha("modelo de veículo sem materiais");
    for (int i = 0; filho(b, mats, 7, i, &e); i++) {
        Parte s = {0}; const u8 *c = em(b, e.o + 16, 3); u32 k = c[0] << 16 | c[1] << 8 | c[2]; Bloco t;
        for (int j = 0; j < 3; j++) s.cor[j] = c[j];
        if (k == 0x3CFF00) s.troca = 1; else if (k == 0xFF00AF) s.troca = 2;
        else if (k == 0xFFAF00 || k == 0x00FFC8 || k == 0xB9FF00 || k == 0xFF3C00) s.cor[0] = s.cor[1] = s.cor[2] = 255;  /* lanternas */
        if (filho(b, e, 6, 0, &t) && filho(b, t, 2, 0, &x)) minusculo(s.tex, em(b, x.o, x.n), x.n, 33);
        for (int j = 0; j < nv; j++) novo[j] = -1;
        s.t = pega(nt * sizeof *s.t);
        for (int j = 0; j < nt; j++) if (r16(b, tri + 8 * j + 4) == i) { int v[3] = {r16(b, tri + 8 * j + 2), r16(b, tri + 8 * j), r16(b, tri + 8 * j + 6)}; for (int m = 0; m < 3; m++) { if (v[m] >= nv) falha("modelo de veículo estragado"); novo[v[m]] = 0; s.t[s.nt][m] = v[m]; } s.nt++; }
        if (!s.nt) continue;
        for (int j = 0; j < nv; j++) if (!novo[j]) novo[j] = s.nv++;
        s.v = pega(s.nv * sizeof *s.v);
        for (int j = 0; j < nv; j++) if (novo[j] >= 0) { double *v = s.v[novo[j]]; v[0] = P[j][0] * ENCOLHE; v[1] = P[j][1] * ENCOLHE; v[2] = meio + (P[j][2] - meio) * ENCOLHE; memcpy(v + 3, N[j], 24); v[6] = rf(b, uv + 8 * (size_t)j); v[7] = rf(b, uv + 8 * (size_t)j + 4); }
        for (int j = 0; j < s.nt; j++) for (int m = 0; m < 3; m++) s.t[j][m] = novo[s.t[j][m]];
        *MAIS(r.p, r.n) = s;
    }
    double z[3] = {0}; leva(roda, z, 0); r.alto = raio - z[2]; free(P); free(N); free(novo); free(quadro); free(pai); free(nome); return r;
}
static u8 (*paleta)[3]; static int npaleta;
static void texto_rw(Buf *s, const char *t) { Buf b = {0}; size_t n = strlen(t); poe(&b, t, n); poe(&b, 0, 4 - n % 4); bloco(s, 2, &b); }
static u8 satura(double v) { return v >= 255 ? 255 : v <= 0 ? 0 : (u8)(int)v; }
static Buf monta_grupo(const Grupo *g, Molde *moldes) {
    static const double SOL[3] = {.4505, -.3504, .8209}, LUZ[2] = {.55, .30}, TOM[2][3] = {{1, 1, 1}, {.92, .94, 1.12}};  /* direção do sol e brilho de dia e de noite */
    Buf V = {0}, X = {0}, UV = {0}, dia = {0}, noite = {0}; struct { const char *tex; Buf t; } T[64]; int nT = 0, nv = 0, nt = 0;
    for (int i = 0; i < g->n; i++) {
        const Vaga *q = &g->v[i]; Molde *m = 0; for (int k = 0; k < D.nmod; k++) if (D.mod[k].id == q->m) m = &moldes[k];
        if (!m) falha("vaga com veículo desconhecido");
        double s = sin(q->g), c = cos(q->g), k = 1 / sqrt(1 + q->sobe * q->sobe), f[3] = {-s * k, c * k, q->sobe * k}, d = c * f[0] + s * f[1] + q->lado * f[2], r[3] = {c - f[0] * d, s - f[1] * d, q->lado - f[2] * d};
        k = 1 / sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]); for (int j = 0; j < 3; j++) r[j] *= k;
        double u[3] = {r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]}, *eixo[3] = {r, f, u}, luz[3]; for (int j = 0; j < 3; j++) luz[j] = eixo[j][0] * SOL[0] + eixo[j][1] * SOL[1] + eixo[j][2] * SOL[2];
        double x = q->x - g->o[0], y = q->y - g->o[1], z = q->z + m->alto - g->o[2];
        for (int j = 0; j < m->n; j++) {
            Parte *p = &m->p[j]; int cor[3], t = 0; for (int w = 0; w < 3; w++) { int n = p->troca == 1 ? q->c1 : q->c2; if (p->troca && (n < 0 || n >= npaleta)) falha("carcols.dat sem a cor %d", n); cor[w] = p->troca ? paleta[n][w] : p->cor[w]; }
            while (t < nT && strcmp(T[t].tex, p->tex)) t++;
            if (t == nT) { if (nT == 64) falha("texturas demais nos veículos"); T[nT].tex = p->tex; memset(&T[nT++].t, 0, sizeof(Buf)); }
            for (int w = 0; w < p->nt; w++) for (int n = 0; n < 3; n++) p32(&T[t].t, p->t[w][n] + nv);
            for (int w = 0; w < p->nv; w++) {
                double *v = p->v[w], a = v[3] * luz[0] + v[4] * luz[1] + v[5] * luz[2], b;
                double o[3] = {x, y, z}; for (int n = 0; n < 3; n++) { o[n] = o[n] + r[n] * v[0] + f[n] * v[1] + u[n] * v[2]; pf(&V, o[n]); } poe(&X, o, sizeof o); pf(&UV, v[6]); pf(&UV, v[7]); b = .60 + .42 * (a > 0 ? a : 0) + .06 * v[5];
                for (int h = 0; h < 2; h++) { for (int n = 0; n < 3; n++) p8(h ? &noite : &dia, satura(cor[n] * b * LUZ[h] * TOM[h][n])); p8(h ? &noite : &dia, 255); }
            }
            nv += p->nv; nt += p->nt;
        }
    }
    if (nv > 65000) falha("grupo de vagas grande demais");
    double lo[3] = {1e9, 1e9, 1e9}, hi[3] = {-1e9, -1e9, -1e9}, c[3] = {0}, raio = 0, *v = (double *)X.p;
    for (int i = 0; i < 3 * nv; i++) { if (v[i] < lo[i % 3]) lo[i % 3] = v[i]; if (v[i] > hi[i % 3]) hi[i % 3] = v[i]; }
    if (nv) for (int k = 0; k < 3; k++) c[k] = (lo[k] + hi[k]) / 2;
    for (int i = 0; i < nv; i++) { double d = sqrt(pow(v[3 * i] - c[0], 2) + pow(v[3 * i + 1] - c[1], 2) + pow(v[3 * i + 2] - c[2], 2)); if (d > raio) raio = d; }
    free(X.p); Buf s = {0}, geo = {0}, b = {0}, e = {0}, h = {0};
    p16(&b, 0x2E); p8(&b, 1); p8(&b, 0); p32(&b, nt); p32(&b, nv); p32(&b, 1); junta(&b, &dia); junta(&b, &UV);
    for (int i = 0; i < nT; i++) { u32 *t = (u32 *)T[i].t.p; for (size_t k = 0; k < T[i].t.n / 12; k++) { p16(&b, t[3 * k + 1]); p16(&b, t[3 * k]); p16(&b, i); p16(&b, t[3 * k + 2]); } }
    for (int k = 0; k < 3; k++) pf(&b, c[k]); pf(&b, raio + .01); p32(&b, 1); p32(&b, 0); junta(&b, &V); bloco(&geo, 1, &b);
    p32(&b, nT); for (int i = 0; i < nT; i++) p32(&b, ~0u); bloco(&e, 1, &b);
    for (int i = 0; i < nT; i++) {
        Buf m = {0}; int tem = *T[i].tex != 0; p32(&b, 0); p32(&b, ~0u); p32(&b, 0); p32(&b, tem); pf(&b, 1); pf(&b, 0); pf(&b, 1); bloco(&m, 1, &b);
        if (tem) { Buf t = {0}; p32(&b, 0x1106); bloco(&t, 1, &b); texto_rw(&t, T[i].tex); texto_rw(&t, ""); vazio(&t); bloco(&m, 6, &t); }
        vazio(&m); bloco(&e, 7, &m);
    }
    bloco(&geo, 8, &e); p32(&b, 0); p32(&b, nT); p32(&b, nt * 3); for (int i = 0; i < nT; i++) { p32(&b, (u32)(T[i].t.n / 4)); p32(&b, i); junta(&b, &T[i].t); } bloco(&e, 0x50E, &b);
    p32(&b, 1); junta(&b, &noite); bloco(&e, 0x253F2F9, &b); bloco(&geo, 3, &e);
    p32(&b, 1); p32(&b, 0); p32(&b, 0); bloco(&h, 1, &b);
    p32(&b, 1); for (int i = 0; i < 12; i++) pf(&b, i < 9 && !(i % 4)); p32(&b, ~0u); p32(&b, 0); bloco(&e, 1, &b); { Buf n = {0}, x = {0}; poe(&n, g->nome, strlen(g->nome)); bloco(&x, 0x253F2FE, &n); bloco(&e, 3, &x); } bloco(&h, 0xE, &e);
    p32(&b, 1); bloco(&e, 1, &b); bloco(&e, 0xF, &geo); bloco(&h, 0x1A, &e);
    p32(&b, 0); p32(&b, 0); p32(&b, 5); p32(&b, 0); bloco(&e, 1, &b); vazio(&e); bloco(&h, 0x14, &e); vazio(&h); bloco(&s, 0x10, &h); return s;
}
static int campos(char *l, char **c, int max) {  /* corta em vírgulas e tira os espaços */
    int n = 0; char *p = strchr(l, '#'); if (p) *p = 0;
    while (l && n < max) { while (isspace((u8)*l)) l++; c[n++] = l; p = strchr(l, ','); char *f = p ? p : l + strlen(l); while (f > l && isspace((u8)f[-1])) f--; *f = 0; l = p ? p + 1 : 0; }
    return n;
}
static int por_texto(const void *a, const void *b) { return strcmp(*(char **)a, *(char **)b); }
static void carros(void) {
    double *raio = pega(D.nmod * sizeof *raio); Molde *moldes = pega(D.nmod * sizeof *moldes); Buf b = le(jogo, "data/vehicles.ide"), s = {0}; Linhas l = linhas(&b); char *c[16];
    for (int i = 0; i < l.n; i++) if (campos(l.l[i], c, 16) >= 14 && isdigit((u8)*c[0])) for (int k = 0; k < D.nmod; k++) if (atoi(c[0]) == D.mod[k].id) raio[k] = strtod(c[12], 0) / 2;
    b = le(jogo, "data/carcols.dat"); l = linhas(&b);
    for (int i = 0, dentro = 0; i < l.n; i++) {
        char *p = strchr(l.l[i], '#'); if (p) *p = 0; p = l.l[i]; while (isspace((u8)*p)) p++; size_t n = strlen(p); while (n && isspace((u8)p[n - 1])) p[--n] = 0;
        if (!strcmp(p, "col")) dentro = 1; else if (!strcmp(p, "end")) dentro = 0;
        else if (dentro && *p) { int k = npaleta; MAIS(paleta, npaleta); for (int j = 0; j < 3; j++) { while (*p && !isdigit((u8)*p)) p++; paleta[k][j] = (u8)strtol(p, &p, 10); } }  /* uma linha do jogo traz ponto no lugar da vírgula */
    }
    Buf *fontes = pega((D.nmod + 1) * sizeof *fontes); fontes[0] = le(jogo, "models/generic/vehicle.txd"); char **usa = 0; int nusa = 0, n = 0;
    for (int k = 0; k < D.nmod; k++) {
        char arq[40]; snprintf(arq, sizeof arq, "%s.dff", D.mod[k].nome); if (!do_jogo(arq, &b) || !raio[k]) falha("veículo ausente no jogo: %s", D.mod[k].nome);
        moldes[k] = molde(&b, raio[k]); free(b.p); snprintf(arq, sizeof arq, "%s.txd", D.mod[k].nome); do_jogo(arq, &fontes[k + 1]);
        for (int j = 0; j < moldes[k].n; j++) if (*moldes[k].p[j].tex) *MAIS(usa, nusa) = moldes[k].p[j].tex;
    }
    qsort(usa, nusa, sizeof *usa, por_texto);
    for (int i = 0; i < nusa; i++) {
        if (i && !strcmp(usa[i], usa[i - 1])) continue;
        int achou = 0; char nome[33]; Bloco t; for (int k = 0; !achou && k <= D.nmod; k++) for (int j = 0; !achou && textura_do_txd(&fontes[k], &j, nome, &t);) if (!strcmp(nome, usa[i])) { textura(&s, &fontes[k], t, nome); achou = 1; n++; }
        if (!achou) anota("aviso: falta a textura de veículo %s", usa[i]);
    }
    s = txd(&s, n); encaixa("bsbcar.txd", &s); char arq[40];
    for (int i = 0; i < D.ng; i++) { s = monta_grupo(&D.g[i], moldes); snprintf(arq, sizeof arq, "%s.dff", D.g[i].nome); encaixa(arq, &s); }
}

/* --- rotas e radar de San Andreas na numeração do mundo grande ----------------------------------------------------------- */
static int bloco_novo(int a) { int meio = (NA - 8) / 2; return a % 8 + meio + NA * (a / 8 + meio); }
static int radar_novo(int i) { return i % 12 + NR / 2 - 6 + NR * (i / 12 + NR / 2 - 6); }
static int area(int a) { if (a > 63) falha("rota aponta para um bloco que não existe"); return bloco_novo(a); }
static Buf fla4(const Buf *d) {  /* nodesN.dat no formato do limit adjuster, que guarda posições de 32 bits */
    u32 nos = r32(d, 0), carro = r32(d, 4), peds = r32(d, 8), trechos = r32(d, 12), lig = r32(d, 16); size_t o = 20; Buf b = {0}; u8 *de_carro;
    if (nos > 65535 || trechos > 65535 || lig > 65535) falha("rotas em formato desconhecido");
    de_carro = pega(lig); p32(&b, ~0u); poe(&b, "FLA4", 4); p32(&b, nos); p32(&b, carro); p32(&b, peds); p32(&b, trechos); p32(&b, lig);
    for (u32 i = 0; i < nos; i++, o += 28) {
        int liga = r16(d, o + 16), quantas = r32(d, o + 24) & 15; if (i < carro) for (int k = liga; k < liga + quantas && k < (int)lig; k++) de_carro[k] = 1;  /* só as ligações dos nós de carro apontam para um trecho */
        poe(&b, 0, 8); poe(&b, em(d, o + 8, 10), 10); p16(&b, area(r16(d, o + 18))); poe(&b, em(d, o + 20, 8), 8);
        for (int k = 0; k < 3; k++) p32(&b, (u32)(int16_t)r16(d, o + 8 + 2 * k)); p32(&b, 0);
    }
    for (u32 i = 0; i < trechos; i++, o += 14) { poe(&b, em(d, o, 4), 4); p16(&b, area(r16(d, o + 4))); poe(&b, em(d, o + 6, 8), 8); p16(&b, 0); p32(&b, (u32)(int16_t)r16(d, o)); p32(&b, (u32)(int16_t)r16(d, o + 2)); }
    if (!lig) { poe(&b, 0, nos ? 1152 : 0); poe(&b, "EOF", 4); free(de_carro); return b; }
    for (u32 i = 0; i < lig; i++, o += 4) { int a = r16(d, o); p16(&b, a < 64 ? bloco_novo(a) : a); p16(&b, r16(d, o + 2)); }
    poe(&b, em(d, o, 768), 768); o += 768;
    for (u32 i = 0; i < lig; i++, o += 2) { int k = r16(d, o); p32(&b, de_carro[i] ? (u32)bloco_novo(k >> 10) << 16 | (k & 1023) : 0); }
    size_t n = lig + 192, resto; poe(&b, em(d, o, n), n); o += n; resto = d->n - o < n ? d->n - o : n; poe(&b, em(d, o, resto), resto); poe(&b, 0, n - resto); poe(&b, "EOF", 4); free(de_carro); return b;
}
static void rotas_e_radar(void) {
    char a[24], n[24]; Buf b, c;
    for (int i = 0; i < 64; i++) { snprintf(a, sizeof a, "nodes%d.dat", i); if (!do_jogo(a, &b)) falha("falta %s no gta3.img", a); c = fla4(&b); free(b.p); snprintf(n, sizeof n, "nodes%d.dat", bloco_novo(i)); encaixa(n, &c); }
    for (int i = 0; i < 144; i++) { snprintf(a, sizeof a, "radar%02d.txd", i); if (!do_jogo(a, &b)) falha("falta %s no gta3.img", a); snprintf(n, sizeof n, "radar%02d.txd", radar_novo(i)); encaixa(n, &b); }
}

/* --- arquivos de dados ------------------------------------------------------------------------------------------------- */
static int fura(Buf *s, const char *l) {  /* tira o retângulo da ilha de uma placa de mar. Placas de outro formato ficam como estão */
    double v[28], *f = D.furo; const char *p = l; char *q; int n = 0; while (n < 28) { v[n] = strtod(p, &q); if (q == p) return 0; p = q; n++; }
    double x0 = v[0], y0 = v[1], x1 = v[7], y1 = v[15]; if (v[8] != y0 || v[14] != x0 || v[21] != x1 || v[22] != y1 || x0 >= x1 || y0 >= y1) return 0;
    double a = x0 > f[0] ? x0 : f[0], b = y0 > f[1] ? y0 : f[1], c = x1 < f[2] ? x1 : f[2], d = y1 < f[3] ? y1 : f[3]; if (a >= c || b >= d) return 0;
    for (int k = 2; k < 7; k++) if (v[7 + k] != v[k] || v[14 + k] != v[k] || v[21 + k] != v[k]) return 0;
    double r[4][4] = {{x0, y0, x1, b}, {x0, d, x1, y1}, {x0, b, a, d}, {c, b, x1, d}}; char t[700];  /* ao sul, ao norte, a oeste e a leste do vão */
    for (int i = 0; i < 4; i++) {
        if (r[i][0] >= r[i][2] || r[i][1] >= r[i][3]) continue;
        size_t k = 0; for (int j = 0; j < 4; j++) k += snprintf(t + k, sizeof t - k, "%.1f %.1f %.5f %.5f %.5f %.5f %.5f    ", r[i][j & 1 ? 2 : 0], r[i][j & 2 ? 3 : 1], v[2], v[3], v[4], v[5], v[6]);
        snprintf(t + k, sizeof t - k, "%s", p + strspn(p, " \t")); linha(s, t);
    }
    return 1;
}
static void agua(void) {
    Buf b = le(jogo, "data/water.dat"), s = {0}; Linhas l = linhas(&b); while (l.n && !*l.l[l.n - 1]) l.n--;
    for (int i = 0; i < l.n; i++) if (!D.tem_furo || !fura(&s, l.l[i])) linha(&s, l.l[i]);
    for (int i = 0; i < D.nagua; i++) linha(&s, D.agua[i]); grava(pasta, "data/water.dat", &s); free(s.p); free(b.p);
}
/* O Project Eagle já tem blocos vazios de rota e de radar no lugar da ilha. Entre nomes repetidos vale o do primeiro IMG, então o nosso tem
 * de vir antes dos dele: o default.dat é lido antes do gta.dat. E o Eagle desliga a parte do Mod Loader que acha IMGs dentro dos mods:
 * aqui vai o caminho verdadeiro, a partir da pasta do jogo. */
static void img_na_frente(void) {
    size_t n = wcslen(jogo); char c[MAX_PATH * 3] = "IMG ", *p = c + 4; const wchar_t *q = pasta + n;
#ifdef PROGRAMA
    q = L"modloader\\Brasilia\\";  /* nos testes a pasta fica fora do jogo */
#else
    if (_wcsnicmp(pasta, jogo, n)) falha("a pasta do mod não está dentro da pasta do jogo");
#endif
    for (; *q; q++) { if (*q > 126 || *q <= ' ') falha("o caminho do mod tem espaço ou acento. Deixe a pasta com o nome Brasilia, direto em modloader"); *p++ = (char)*q; }
    strcpy(p, "models\\ilha.img"); Buf b = le(jogo, "data/default.dat"), s = {0}; Linhas l = linhas(&b); linha(&s, c); for (int i = 0; i < l.n; i++) linha(&s, l.l[i]); grava(pasta, "data/default.dat", &s); free(s.p); free(b.p);
}
static void vistas(void) {  /* árvores e postes usados em Brasília aparecem até onde começa o desenho distante */
    static const char *const arq[] = {"vegepart.IDE", "dynamic.ide", "dynamic2.ide"}; int achadas = 0;
    for (int a = 0; a < 3; a++) {
        char de[60]; snprintf(de, sizeof de, "data/maps/generic/%s", arq[a]); Buf b = le(jogo, de), s = {0}; Linhas l = linhas(&b);
        for (int i = 0; i < l.n; i++) {
            char *p = l.l[i], *v[4]; int n = 0, id, k; for (char *q = p; (q = strchr(q, ',')); q++) if (n++ < 4) v[n - 1] = q;
            while (isspace((u8)*p)) p++; id = atoi(p); for (k = 0; k < D.nvis && D.vis[k].id != id; k++);
            if (n != 4 || !isdigit((u8)*p) || k == D.nvis) { linha(&s, l.l[i]); continue; }
            char num[20]; snprintf(num, sizeof num, " %d", D.vis[k].vista); poe(&s, l.l[i], v[2] + 1 - l.l[i]); poe(&s, num, strlen(num)); linha(&s, v[3]); achadas++;
        }
        grava(pasta, de, &s); free(s.p); free(b.p);
    }
    if (achadas != D.nvis) anota("aviso: %d de %d modelos com distância ajustada", achadas, D.nvis);
}
static size_t nome_e_resto(const char *l, const char **resto) {  /* object.dat: nome até espaço, vírgula ou ponto e vírgula */
    size_t n = strcspn(l, " \t,;"), m = n + strspn(l + n, " \t,"); *resto = l + m; return n && m > n && l[m] ? n : 0;
}
static void objetos(void) {  /* peças que ainda não caem ao serem atingidas: as do jogo copiam os parâmetros de uma parecida */
    Buf b = le(jogo, "data/object.dat"), s = {0}; Linhas l = linhas(&b); int fim = 0; const char *r; while (fim < l.n && *l.l[fim] != '*') fim++;  /* o motor para de ler na primeira linha com asterisco */
    for (int i = 0; i < fim; i++) linha(&s, l.l[i]);
    for (int k = 0; k < D.ncai; k++) {
        const char *como = strchr(D.como[k], ',') ? D.como[k] : 0; int tem = 0;
        for (int i = 0; i < fim; i++) { size_t n = nome_e_resto(l.l[i], &r); if (!n) continue; if (n == strlen(D.cai[k]) && !_strnicmp(l.l[i], D.cai[k], n)) tem = 1; if (!strchr(D.como[k], ',') && n == strlen(D.como[k]) && !_strnicmp(l.l[i], D.como[k], n)) como = r; }
        if (tem) continue; if (!como) { anota("aviso: object.dat sem %s", D.como[k]); continue; }
        poe(&s, D.cai[k], strlen(D.cai[k])); poe(&s, ", ", 2); linha(&s, como);
    }
    for (int i = fim; i < l.n; i++) linha(&s, l.l[i]); grava(pasta, "data/object.dat", &s); free(s.p); free(b.p);
}
static void bloqueios(void) {  /* ruas que a polícia fecha: endereços dos nós no mundo grande */
    Buf b = le(jogo, "data/Paths/ROADBLOX.DAT"); for (size_t o = 4; o + 3 < b.n; o += 4) { u16 a = r16(&b, o); if (a < 64) { a = (u16)bloco_novo(a); memcpy(b.p + o, &a, 2); } } grava(pasta, "data/ROADBLOX.DAT", &b); free(b.p);
}

/* --- montagem ---------------------------------------------------------------------------------------------------------- */
static const char SELO[] = "montado.txt";
static void selo(char *s, size_t n) {  /* muda se um IMG do jogo mudar ou se o ZIP for extraído de novo por cima */
    const char *const arq[] = {"models/ilha.img", "data/water.dat", "data/object.dat", D.eagle ? "data/default.dat" : "data/ROADBLOX.DAT", "data/maps/generic/vegepart.IDE", "data/maps/generic/dynamic.ide", "data/maps/generic/dynamic2.ide"};
    size_t k = snprintf(s, n, "%s", D.versao); u32 outros = 2166136261u;
    for (int i = 1; i < nfontes; i++) { WIN32_FILE_ATTRIBUTE_DATA a = {0}; wchar_t c[MAX_PATH]; caminho(c, jogo, nome_fonte[i]); GetFileAttributesExW(c, GetFileExInfoStandard, &a); outros = ((outros ^ a.nFileSizeLow) * 16777619u ^ a.ftLastWriteTime.dwLowDateTime) * 16777619u; }
    if (nfontes > 1) k += snprintf(s + k, n - k, " %d.%lx", nfontes, (unsigned long)outros);
    for (int i = -1; i < 7 && k < n; i++) {
        WIN32_FILE_ATTRIBUTE_DATA a = {0}; wchar_t c[MAX_PATH]; const char *nome = i < 0 ? "models/gta3.img" : arq[i]; caminho(c, i < 0 ? jogo : pasta, nome); if (!GetFileAttributesExW(c, GetFileExInfoStandard, &a)) falha("não encontrei %s", nome);
        k += snprintf(s + k, n - k, " %lx.%lx%08lx", a.nFileSizeLow, a.ftLastWriteTime.dwHighDateTime, a.ftLastWriteTime.dwLowDateTime);
    }
}
static void monta(void) {
    char quer[500], tem[500] = {0}; selo(quer, sizeof quer); FILE *f = abre(pasta, SELO, L"rb"); if (f) { fread(tem, 1, sizeof tem - 1, f); fclose(f); if (!strcmp(quer, tem)) { anota("mapa já montado"); return; } }
    wchar_t c[MAX_PATH]; caminho(c, pasta, SELO); DeleteFileW(c); DWORD t = GetTickCount();
    for (int i = 0; i < nfontes; i++) fonte[i] = abre_img(jogo, nome_fonte[i], L"rb");
    il = abre_img(pasta, "models/ilha.img", L"r+b"); livre = D.base; if (_fseeki64(il.f, (long long)livre * SETOR, SEEK_SET)) falha("ilha.img incompleto"); ultima = 0;
    texturas(); carros(); if (!D.eagle) rotas_e_radar(); if (ultima != il.e + il.n - 1) falha("sobraram lugares vagos no ilha.img"); agua(); vistas(); objetos(); if (D.eagle) img_na_frente(); else bloqueios();
    if (fflush(il.f) || fseek(il.f, 8, SEEK_SET) || fwrite(il.e, sizeof *il.e, il.n, il.f) != il.n || fclose(il.f)) falha("não consegui gravar o mapa. O disco está cheio?");
    for (int i = 0; i < nfontes; i++) fclose(fonte[i].f);
    selo(quer, sizeof quer); Buf s = {(u8 *)quer, strlen(quer), 0}; grava(pasta, SELO, &s); anota("mapa montado: %d arquivos em %lu ms", postas, GetTickCount() - t);
}

#ifdef PROGRAMA
int main(int n, char **a) {  /* brasilia.exe PASTA_DO_MOD PASTA_DO_GTA: monta sem abrir o jogo, para os testes */
    if (n != 3) return 2;
    registro = stdout; MultiByteToWideChar(CP_ACP, 0, a[1], -1, pasta, MAX_PATH - 1); wcscat(pasta, L"\\"); MultiByteToWideChar(CP_ACP, 0, a[2], -1, jogo, MAX_PATH - 1); wcscat(jogo, L"\\");
    if (setjmp(saida)) { printf("ERRO: %s\n", motivo); return 1; }
    instrucoes(); acha_fontes(); monta(); return 0;
}
#else
/* --- jogo aberto ------------------------------------------------------------------------------------------------------- */
static const wchar_t TITULO[] = L"Brasília no GTA San Andreas";
static void sai(void) { if (registro) fclose(registro); TerminateProcess(GetCurrentProcess(), 1); }  /* estamos dentro do DllMain: ExitProcess poderia travar */
static void para(const wchar_t *t) { MessageBoxW(0, t, TITULO, MB_ICONWARNING | MB_SETFOREGROUND | MB_TOPMOST); sai(); }

/* fastman92limitAdjuster_GTASA.ini: liga só o que a ilha precisa e deixa o resto como o jogador pôs. Devolve quantas opções mudam, -1 se
 * faltar uma e -2 se outro mapa já usa um mundo maior: encolhê-lo quebraria esse mapa */
static int acerta_ini(Buf *b, Buf *s) {
    Linhas l = linhas(b); int muda = 0; int *onde = pega(D.nlim * sizeof *onde), *ativa = pega(D.nlim * sizeof *ativa); char **nova = pega(l.n * sizeof *nova);
    for (int k = 0; k < D.nlim; k++) onde[k] = -1;
    for (int i = 0; i < l.n; i++) {
        char *p = l.l[i], *q; int a = *p != '#'; if (!a) p++; while (*p == ' ' || *p == '\t') p++; if (!(q = strchr(p, '=')) || *p == ';' || *p == '[') continue;
        while (q > p && isspace((u8)q[-1])) q--; for (int k = 0; k < D.nlim; k++) if (strlen(D.lim[k].nome) == (size_t)(q - p) && !strncmp(p, D.lim[k].nome, q - p) && (onde[k] < 0 || (a && !ativa[k]))) { onde[k] = i; ativa[k] = a; }
    }
    for (int k = 0; k < D.nlim; k++) {
        if (onde[k] < 0) { anota("o limit adjuster não tem a opção %s%s", D.lim[k].nome, D.lim[k].opcional ? ", que é opcional" : ""); if (D.lim[k].opcional) continue; return -1; }
        char *v = strchr(l.l[onde[k]], '=') + 1, *f; long n = strtol(v, &f, 0); if (ativa[k] && (f == v ? !D.lim[k].exato : D.lim[k].exato ? n == D.lim[k].v : n >= D.lim[k].v)) continue;
        if (ativa[k] && D.lim[k].exato && n > D.lim[k].v && strstr(D.lim[k].nome, "map size")) { anota("o mundo deste jogo já é maior que o nosso: \"%s\"", l.l[onde[k]]); return -2; }
        nova[onde[k]] = pega(100); snprintf(nova[onde[k]], 100, "%s = %ld", D.lim[k].nome, D.lim[k].v); anota("limit adjuster: \"%s\" passa a \"%s\"", l.l[onde[k]], nova[onde[k]]); muda++;
    }
    for (int i = 0; i < l.n; i++) linha(s, nova[i] ? nova[i] : l.l[i]);
    return muda;
}
/* A conversão total (até a 0.2.0) e a cópia de instalar_ilha.py já têm Brasília no gta.dat; na primeira nem existe mais San Andreas */
static void outra_instalacao(void) {
    Buf b = le(jogo, "data/gta.dat"); _strlwr((char *)b.p); char *p = (char *)b.p;
    if (!strstr(p, "brasilia.img") && !strstr(p, "ilha.img")) return;
    anota("o gta.dat do jogo já traz outra instalação de Brasília"); free(b.p);
    para(L"Esta pasta já tem outra instalação de Brasília, feita pelo INSTALAR.bat ou por uma cópia de testes, e esta versão não funciona por cima dela.\n\nUse um GTA San Andreas 1.0 com o mapa original.\n\nPara voltar a jogar a versão antiga aqui, tire a pasta do mod de dentro de modloader.");
}
/* As duas versões do mod não se trocam: a normal cairia em cima dos estados do Project Eagle e encolheria o mundo dele */
static void mundo_certo(void) {
    Buf b = le(jogo, "data/gta.dat"); _strlwr((char *)b.p); int tem = strstr((char *)b.p, "s&s\\cdimages\\") != 0; free(b.p); if (tem == D.eagle) return;
    anota(tem ? "o jogo tem o Project Eagle, e esta é a versão normal do mod" : "esta é a versão para o Project Eagle, e o jogo não o tem");
    para(tem ? L"Este jogo tem o Project Eagle, e esta versão de Brasília é para o San Andreas normal. Nada foi mudado.\n\nUse o ZIP \"para Project Eagle\", da mesma página de downloads.\n\nPara jogar sem Brasília, tire a pasta do mod de dentro de modloader."
             : L"Esta versão de Brasília é para o Project Eagle, e não o encontrei neste jogo.\n\nPara o San Andreas normal, use o outro ZIP, da mesma página de downloads.");
}
static void limites(void) {
    static const char INI[] = "fastman92limitAdjuster_GTASA.ini", ANTES[] = "fastman92limitAdjuster_GTASA.ini.antes-de-brasilia"; char COPIA[80]; wchar_t de[MAX_PATH], para_[MAX_PATH], t[600];
    if (!GetModuleHandleW(L"$fastman92limitAdjuster.asi") && !GetModuleHandleW(L"$fastman92limitAdjuster")) {
        anota("limit adjuster ausente");
        para(L"Brasília precisa do fastman92 limit adjuster, e ele não abriu.\n\nPonha na pasta do jogo, ao lado do gta_sa.exe:\n  $fastman92limitAdjuster.asi\n  as DLLs que vêm com ele\n\nPara jogar sem Brasília, tire a pasta do mod de dentro de modloader.");
    }
    caminho(de, jogo, INI); if (GetFileAttributesW(de) == INVALID_FILE_ATTRIBUTES) para(L"Falta o arquivo fastman92limitAdjuster_GTASA.ini na pasta do jogo. O fastman92 limit adjuster deveria tê-lo criado. Veja se a pasta do jogo aceita gravação.");
    Buf b = le(jogo, INI), s = {0}; int n = acerta_ini(&b, &s);
    if (n == -1) para(L"Esta versão do fastman92 limit adjuster não tem todas as opções de que Brasília precisa. Use a 6.5 ou uma mais nova.");
    if (n == -2) para(L"Outro mapa instalado neste jogo usa um mundo maior que o de Brasília. Diminuí-lo quebraria esse mapa, então nada foi mudado.\n\nPara jogar sem Brasília, tire a pasta do mod de dentro de modloader.");
    if (!n) return;
    for (int i = 1; i < 100; i++) { snprintf(COPIA, sizeof COPIA, i > 1 ? "%s-%d" : "%s", ANTES, i); caminho(para_, jogo, COPIA); if (GetFileAttributesW(para_) == INVALID_FILE_ATTRIBUTES) break; }  /* uma cópia antiga pode ser de outro .ini */
    swprintf(t, 600, L"Para caber no mapa, Brasília precisa mudar %d opções do fastman92 limit adjuster.\n\nO arquivo de agora fica guardado como\n%hs\n\nPosso mudar? O jogo vai fechar; depois é só abrir de novo.", n, COPIA);
    if (MessageBoxW(0, t, TITULO, MB_YESNO | MB_ICONQUESTION | MB_SETFOREGROUND | MB_TOPMOST) != IDYES) { anota("o jogador não quis mudar o limit adjuster"); para(L"Nada foi mudado. Sem essas opções o jogo não abre com Brasília.\n\nPara jogar sem ela, tire a pasta do mod de dentro de modloader."); }
    if (!CopyFileW(de, para_, TRUE)) sem_permissao(COPIA);
    grava(jogo, INI, &s); anota("limit adjuster acertado: abrir o jogo de novo"); sai();
}

/* remendos por assinatura no código já carregado; se ela não aparecer o número certo de vezes, nada muda */
static u8 *codigo; static size_t tcodigo;
static void secao_do_codigo(void) {
    u8 *b = (u8 *)GetModuleHandleW(0); IMAGE_NT_HEADERS32 *h = (void *)(b + *(u32 *)(b + 0x3C)); IMAGE_SECTION_HEADER *s = IMAGE_FIRST_SECTION(h);
    for (int i = 0; i < h->FileHeader.NumberOfSections; i++) if (!memcmp(s[i].Name, ".text", 6)) { codigo = b + s[i].VirtualAddress; tcodigo = s[i].Misc.VirtualSize; return; }
}
static void escreve(u8 *p, u8 v) { DWORD o; if (VirtualProtect(p, 1, PAGE_EXECUTE_READWRITE, &o)) { *p = v; VirtualProtect(p, 1, o, &o); FlushInstructionCache(GetCurrentProcess(), p, 1); } }
static void remenda(const char *nome, const u8 *s, size_t n, const int (*troca)[2], int nt) {
    u8 *onde = 0; int v = 0; for (u8 *p = codigo, *f = codigo + tcodigo - n; codigo && p < f && (p = memchr(p, *s, f - p)); p++) if (!memcmp(p, s, n)) { onde = p; v++; }
    if (v == 1) for (int i = 0; i < nt; i++) escreve(onde + troca[i][0], (u8)troca[i][1]);
    anota("%s: %s", nome, v == 1 ? "aplicado" : "não aplicado (código diferente do esperado)");
}
/* Ao entrar e sair do menu em tela cheia, o jogo destrói e recria o mouse do DirectInput. No Windows atual o registro do novo se
 * perde e a câmera e os cliques param. Os 3 trechos são pulados (je -> jmp): vale o mouse da abertura. */
static void mouse(void) {
    u8 *a[4]; int n = 0, ja = 0; u8 *d0 = 0, *d1 = 0;
    for (u8 *p = codigo, *f = codigo + tcodigo - 24; codigo && p < f && (p = memchr(p, 0x84, f - p)); p++) {
        if (p[1] != 0xC0 || (p[2] != 0x74 && p[2] != 0xEB) || p[4] != 0xE8) continue;  /* EB: o SilentPatch faz o mesmo remendo */
        u8 *q = p + 9; if (*q == 0x6A && q[1] < 2) q += 2; else if ((*q & 0xF8) == 0x50) q++; else continue;
        if (*q != 0xE8 || q[5] != 0x83 || q[6] != 0xC4 || q[7] != 4) continue;
        u8 *x = p + 9 + *(int *)(p + 5), *y = q + 5 + *(int *)(q + 1); if (!n) { d0 = x; d1 = y; } if (x != d0 || y != d1 || n == 3) { n = 9; break; } a[n++] = p + 2; ja += p[2] == 0xEB;
    }
    if (n == 3) for (int i = 0; i < 3; i++) escreve(a[i], 0xEB);
    anota("mouse: %s", n == 3 ? ja == 3 ? "já estava aplicado" : "aplicado" : "não aplicado (código diferente do esperado)");
}
static void remendos(void) {  /* os mesmos de VAGAS_1_0 em instalar.py */
    static const u8 v[] = {0x85, 0xC0, 0x57, 0x8B, 0xE9, 0x74, 0x0B, 0x8B, 0xC8, 0x8B, 0x51, 0x24, 0x89, 0x54, 0x24, 0x10, 0xEB, 0x08, 0xC7, 0x44, 0x24, 0x10, 0, 0, 0, 0x40}; static const int tv[][2] = {{5, 0xEB}, {24, 0x80}, {25, 0xBF}};
    static const u8 l[] = {0x81, 0xE2, 2, 0xFF, 0xFF, 0xFF, 0x52, 0x8B, 0x54, 0x24, 0x0C, 0x52, 0x33, 0xD2, 0x66, 0x8B, 0x50, 0x2C}; static const int tl[][2] = {{2, 1}};
    secao_do_codigo(); remenda("vagas vizinhas", v, sizeof v, tv, 3); remenda("limite de vagas", l, sizeof l, tl, 1); mouse();
}
/* O Open Limit Adjuster mexe nos mesmos limites que o fastman92, e os dois juntos derrubam o jogo. Outros mods podem abrir depois deste,
 * então a conferência fica para quando o jogo pede o ícone da janela: nessa hora todos já abriram. (CreateWindowExA não serve: os mods de
 * modo janela trocam o mesmo ponto.) */
static HICON (WINAPI *le_icone)(HINSTANCE, LPCSTR); static void **lugar;
static HICON WINAPI confere_e_le_icone(HINSTANCE i, LPCSTR nome) {
    static int feito;
    if (!feito++ && (GetModuleHandleW(L"III.VC.SA.LimitAdjuster.asi") || GetModuleHandleW(L"III.VC.SA.LimitAdjuster"))) { anota("Open Limit Adjuster presente"); para(L"O Open Limit Adjuster está ligado, e ele não funciona junto com o fastman92 limit adjuster, de que Brasília precisa.\n\nTire o III.VC.SA.LimitAdjuster.asi do jogo ou da pasta modloader e abra de novo."); }
    return le_icone(i, nome);
}
static void espera_a_janela(void) {
    u8 *b = (u8 *)GetModuleHandleW(0); IMAGE_NT_HEADERS32 *h = (void *)(b + *(u32 *)(b + 0x3C)); u32 rva = h->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress; if (!rva) return;
    for (IMAGE_IMPORT_DESCRIPTOR *d = (void *)(b + rva); d->Name && !lugar; d++) {
        if (_stricmp((char *)b + d->Name, "user32.dll") || !d->OriginalFirstThunk) continue;
        IMAGE_THUNK_DATA32 *n = (void *)(b + d->OriginalFirstThunk), *f = (void *)(b + d->FirstThunk);
        for (; n->u1.AddressOfData; n++, f++) if (!(n->u1.Ordinal & 0x80000000) && !strcmp((char *)((IMAGE_IMPORT_BY_NAME *)(b + n->u1.AddressOfData))->Name, "LoadIconA")) lugar = (void **)&f->u1.Function;
    }
    DWORD o; if (!lugar || !VirtualProtect(lugar, 4, PAGE_READWRITE, &o)) { anota("não encontrei onde o jogo pede o ícone"); return; }
    le_icone = *lugar; *lugar = confere_e_le_icone; VirtualProtect(lugar, 4, o, &o);
}
BOOL WINAPI DllMain(HINSTANCE h, DWORD razao, LPVOID x) {
    (void)x; if (razao != DLL_PROCESS_ATTACH) return TRUE;
    GetModuleFileNameW(h, pasta, MAX_PATH); wchar_t *p = wcsrchr(pasta, '\\'); if (p) p[1] = 0; GetModuleFileNameW(0, jogo, MAX_PATH); p = wcsrchr(jogo, '\\'); if (p) p[1] = 0;
    if (setjmp(saida)) { anota("ERRO: %s", motivo); wchar_t m[400], t[700]; MultiByteToWideChar(CP_UTF8, 0, motivo, -1, m, 400); swprintf(t, 700, L"Não consegui preparar Brasília: %ls.\n\nPara jogar sem ela, tire a pasta do mod de dentro de modloader. Se o problema continuar, abra uma issue no GitHub com o arquivo Brasilia.log.", m); para(t); }
    registro = abre(pasta, "Brasilia.log", L"w"); if (!registro) sem_permissao("Brasilia.log"); instrucoes(); anota("Brasília %s", D.versao);
    outra_instalacao(); mundo_certo(); limites(); acha_fontes(); monta(); remendos(); espera_a_janela(); return TRUE;
}
#endif
