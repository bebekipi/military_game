import os
import random

import pygame

# Semua aset diambil dari folder "Assets" di sebelah file ini
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Assets")

LEBAR, TINGGI = 1344, 756
# tiap jalur: (kiri, kanan, atas, bawah), mengikuti kotak di bg_lvl1
JALUR = [(276, 1075, 204, 289), (262, 1089, 289, 378), (249, 1101, 378, 471),
         (233, 1113, 471, 569), (220, 1128, 569, 669)]
# nama: (hp, damage, jeda tembak (detik), kecepatan jalan)
UNIT = {"ak": (100, 20, 0.8, 30), "m60": (140, 10, 0.2, 25),
        "rpg": (90, 70, 2.5, 22), "tank": (400, 100, 3.0, 15)}


def muat(nama):
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(ASSETS, nama + ext)
        if os.path.exists(path):
            return pygame.image.load(path).convert_alpha()
    return None


def muat_sprite(nama, warna):
    img = muat(nama)
    if img is None:  # kotak pengganti
        img = pygame.Surface((60, 75))
        img.fill(warna)
        return img
    img = pygame.transform.scale(img, (320, 320 * img.get_height() // img.get_width()))
    for x in range(img.get_width()):  # hapus latar magenta
        for y in range(img.get_height()):
            r, g, b, _ = img.get_at((x, y))
            if r > 180 and g < 90 and b > 180:
                img.set_at((x, y), (0, 0, 0, 0))
    img = img.subsurface(img.get_bounding_rect())
    skala = min(110 / img.get_width(), 85 / img.get_height())
    return pygame.transform.scale_by(img, skala)


def petak(baris, kolom):
    kiri, kanan, atas, bawah = JALUR[baris]
    w = (kanan - kiri) / 9
    return pygame.Rect(int(kiri + kolom * w), atas, int(w), bawah - atas)


class Pasukan:
    def __init__(self, jenis, baris, x, arah):
        self.jenis, self.baris, self.x, self.arah = jenis, baris, x, arah
        self.hp_maks, self.damage, self.jeda, self.laju = UNIT[jenis]
        self.hp, self.tunggu = self.hp_maks, 0

    def serang(self, lawan, jangkauan, dt):
        """Tembak lawan terdekat di depan. True jika ada lawan dalam jangkauan."""
        self.tunggu -= dt
        target = [u for u in lawan if u.baris == self.baris
                  and -20 <= (u.x - self.x) * self.arah <= jangkauan]
        if target and self.tunggu <= 0:
            min(target, key=lambda u: abs(u.x - self.x)).hp -= self.damage
            self.tunggu = self.jeda
        return bool(target)


def main():
    pygame.init()
    layar = pygame.display.set_mode((LEBAR, TINGGI), pygame.SCALED)
    jam = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24, bold=True)

    bg = pygame.transform.smoothscale(muat("bg_lvl1"), (LEBAR, TINGGI))
    base = pygame.transform.smoothscale(muat("base_lvl1"), (LEBAR, TINGGI))
    sprite = {}
    for jenis in UNIT:
        sprite[jenis, 1] = muat_sprite(f"pemain_{jenis}", "blue")
        sprite[jenis, -1] = muat_sprite(f"musuh_{jenis}", "red")

    def mulai():
        global pemain, musuh, hp_base, muncul, timer, pilihan
        pemain, musuh = {}, []  # pemain: {(baris, kolom): Pasukan}
        hp_base, muncul, timer, pilihan = 500, 0, 8, "ak"

    mulai()
    global pemain, musuh, hp_base, muncul, timer, pilihan

    while True:
        dt = min(jam.tick(60) / 1000, 0.05)
        selesai = hp_base <= 0 or (muncul == 20 and not musuh)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_r:
                    mulai()
                elif e.unicode in ("1", "2", "3", "4"):
                    pilihan = list(UNIT)[int(e.unicode) - 1]
            if e.type == pygame.MOUSEBUTTONDOWN and not selesai:
                for baris in range(5):
                    for kolom in range(9):
                        kotak = petak(baris, kolom)
                        if kotak.collidepoint(e.pos) and (baris, kolom) not in pemain:
                            pemain[baris, kolom] = Pasukan(pilihan, baris, kotak.centerx, 1)

        if not selesai:
            timer -= dt
            if timer <= 0 and muncul < 20:
                jenis = random.choice(list(UNIT) if muncul > 10 else ["ak", "m60", "rpg"])
                musuh.append(Pasukan(jenis, random.randrange(5), 1220, -1))
                muncul, timer = muncul + 1, random.uniform(4, 6)

            for p in pemain.values():
                p.serang(musuh, 1000, dt)
            for m in musuh:
                if not m.serang(pemain.values(), 90, dt):
                    m.x -= m.laju * dt
                if m.x < JALUR[m.baris][0] - 20:  # sampai di base
                    hp_base -= m.hp_maks
                    m.hp = 0

            pemain = {k: p for k, p in pemain.items() if p.hp > 0}
            musuh = [m for m in musuh if m.hp > 0]

        # ---------- gambar ----------
        layar.blit(bg, (0, 0))
        layar.blit(base, (-20, 0))
        for u in sorted([*pemain.values(), *musuh], key=lambda u: u.baris):
            img = sprite[u.jenis, u.arah]
            rect = img.get_rect(midbottom=(u.x, JALUR[u.baris][3] - 8))
            layar.blit(img, rect)
            pygame.draw.rect(layar, "green", (u.x - 25, rect.top - 8, 50 * max(u.hp, 0) / u.hp_maks, 5))
            if u.tunggu > u.jeda - 0.1:  # kilatan tembakan
                pygame.draw.circle(layar, "yellow", (u.x + 40 * u.arah, rect.centery), 9)

        pygame.draw.rect(layar, "black", (18, 48, 254, 24))
        pygame.draw.rect(layar, "green", (20, 50, max(hp_base, 0) / 2, 20))
        teks = f"HP BASE: {max(hp_base, 0)}   |   Unit [1-4]: {pilihan.upper()}   |   Sisa musuh: {20 - muncul + len(musuh)}"
        if selesai:
            teks = ("GAME OVER" if hp_base <= 0 else "MENANG!") + "  -  tekan R"
        layar.blit(font.render(teks, True, "black"), (20, 15))
        pygame.display.flip()


if __name__ == "__main__":
    main()
    pygame.quit()