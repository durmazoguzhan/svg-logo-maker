<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.png">
    <img alt="svg-logo-maker" src="brand/logo.png" width="440">
  </picture>
</p>

<p align="center">
  Özgün logolar ve eksiksiz marka kimlikleri tasarlayan bir Claude Code eklentisi.<br>
  Her logoyu sıfırdan, SVG olarak, markanın ne yaptığına ve kime hitap ettiğine göre çizer.<br>
  Gerçekçi mockup'lar, kartvizit, antetli kağıt, sosyal medya görselleri, baskı dosyaları ve marka kılavuzu alırsın.
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Türkçe</b>
</p>

<p align="center">
  <a href="https://skills.sh/durmazoguzhan/svg-logo-maker"><img alt="skills.sh" src="https://www.skills.sh/b/durmazoguzhan/svg-logo-maker"></a>
  <a href="LICENSE"><img alt="MIT lisansı" src="https://img.shields.io/badge/licence-MIT-0A1030"></a>
  <img alt="API anahtarı yok" src="https://img.shields.io/badge/API%20key-none-00A056">
</p>

![Ankara'daki mobilya atölyesi Pergel için çizilen on altı logo eskizinden dokuzu, numaralarıyla](docs/img/hero.png)

## Kurulum

```
/plugin marketplace add durmazoguzhan/svg-logo-maker
/plugin install svg-logo-maker@durmazoguzhan-design
```

Diğer ajanlar için: `npx skills add durmazoguzhan/svg-logo-maker`

## Kullanım

> Ankara'da Pergel adında, el yapımı ahşap mobilya üreten küçük bir atölye açıyorum. Logo tasarlar mısın?

Brief bu kadar. Eklenti hangi tarzı istediğini sormaz. Önce müşterinin kim olduğunu
çıkarır ve ona uyan dört çizim tavrı seçer. Her tavrı ayrı bir eskiz ajanı çizer. Her
ajan en az 24 kaba deneme yapar, bunlardan dördünü teslim eder. On altı eskizin hepsini
görür, numarasıyla seçersin. Eklenti hangisini beğendiğini sana söylemez.

![Çalıştırmanın dört adımı: istek, on altı numaralı eskiz, seçilen logo (12), gerçek sahnelerde kit](docs/img/journey.tr.png)

## Ne alırsın

| Seçim yaptığın sayfa | Gerçek sahnelerde | Bütün kit |
|:--:|:--:|:--:|
| ![On altı numaralı eskizin ilk sekizi: amblem, isimle birlikte, ahşap duvarda ve küçük boyda](docs/img/sheet.png) | ![Seçilen logo, bir mobilya atölyesine uygun dokuz sahnede](docs/img/mockups.jpg) | ![Kartvizitin iki yüzü, antetli kağıt, zarf, sosyal medya görseli ve e-posta imzası](docs/img/identity.png) |
| her logo büyük, isimle birlikte, gerçek bir ürünün üzerinde ve küçük boyda | sektörüne uygun fotoğraf mockup'ları | kartvizit, antetli kağıt, zarf, desen, sosyal medya görselleri, kılavuz |

Kitteki metinler senin dilinde yazılır (İngilizce ve Türkçe hazır gelir). Ayrıca ana SVG dosyasını ve renk varyantlarını, favicon'ları, gerçek bir `.ico`
dosyasını ve yazıları path'e çevrilmiş baskı dosyalarını (PDF, EPS) alırsın.

## Nasıl çalışır

```
marka ve müşteri → 4 tavır → 4 eskiz ajanı, en az 24'er deneme
→ hata kontrolü → numaralı sayfa → sen seçersin → kit
```

Opus ya da Sonnet ile çalıştır; eskiz ajanları her zaman Opus kullanır. Sayfa sana
gelmeden önce markanın adını bilmeyen iki ayrı ajan bütün eskizleri okur. İsmi yanlış
okunan, küçülünce dağılan ya da uygunsuz bir şeye benzeyen logo bir kez düzeltmeye gider. Hiçbir eskiz zevke göre
elenmez. Seçtiğin logo temizlenir ve ölçülür: kontrast, baskı gamı, tek renkte yapı ve
16 px'te okunabilirlik. Her dosya elle yazılmış SVG'dir ve düzenlenebilir kalır.

## Neyi kurar, neyi indirir

API anahtarı ve hesap gerekmez, hiçbir veri dışarı gönderilmez. Eklenti senin
makinendeki ücretsiz araçları çalıştırır: resvg ya da Inkscape, ImageMagick ve
Chromium tabanlı bir tarayıcı. Şunları sormadan yapar:

- Pillow, numpy, fontTools, uharfbuzz ve psd-tools eksikse onları PyPI'dan özel bir
  ortama kurar (`~/.local/share/svg-logo-maker/venv`, 237 MB).
- Açık lisanslı fontları GitHub'daki Google Fonts reposundan indirir.
- Ücretsiz PSD mockup'ları mockups-design.com, mrmockup.com ve psdsuckers.com'dan
  `~/.cache/svg-logo-maker` klasörüne indirir. Her mockup 4-290 MB tutar ve bir kez iner.

"Kurma" ya da "indirme" dersen o kısmı atlar. Ayrıntılar [SECURITY.md](SECURITY.md) dosyasında.

## Daha fazlası

- [Diğer logo skill'leriyle karşılaştırma](docs/prior-art.md) (İngilizce)
- [Katkı, eval ve sürümleme](CONTRIBUTING.md) (İngilizce)
- [Atıflar](NOTICE.md) · [Güvenlik](SECURITY.md) · MIT lisansı
