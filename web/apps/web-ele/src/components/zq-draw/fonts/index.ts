/**
 * Font loading for zq-draw.
 *
 * Registers hand-drawn (Excalifont), normal (Nunito) and code (Comic Shanns)
 * font faces via the FontFace API so they are available for both the canvas
 * renderer and the inline text-editor overlay.
 *
 * Xiaolai is loaded via CSS @font-face from public/fonts/Xiaolai/ with
 * unicode-range subsetting so the browser only downloads CJK chunks on demand.
 *
 * Virgil is kept as a backwards-compatible alias that maps to Excalifont.
 */

import './xiaolai.css';

import ExcalifontLatin from './Excalifont/Excalifont-Regular-a88b72a24fb54c9f94e3b5fdaa7481c9.woff2';
import ExcalifontLatinExt from './Excalifont/Excalifont-Regular-be310b9bcd4f1a43f571c46df7809174.woff2';
import ExcalifontCyrillic from './Excalifont/Excalifont-Regular-b9dcf9d2e50a1eaf42fc664b50a3fd0d.woff2';
import ExcalifontGreek from './Excalifont/Excalifont-Regular-41b173a47b57366892116a575a43e2b6.woff2';
import ExcalifontMisc1 from './Excalifont/Excalifont-Regular-3f2c5db56cc93c5a6873b1361d730c16.woff2';
import ExcalifontMisc2 from './Excalifont/Excalifont-Regular-349fac6ca4700ffec595a7150a0d1e1d.woff2';
import ExcalifontDiacritics from './Excalifont/Excalifont-Regular-623ccf21b21ef6b3a0d87738f77eb071.woff2';

import VirgilRegular from './Virgil/Virgil-Regular.woff2';

import NunitoLatin from './Nunito/Nunito-Regular-XRXI3I6Li01BKofiOc5wtlZ2di8HDIkhdTQ3j6zbXWjgeg.woff2';
import NunitoLatinExt from './Nunito/Nunito-Regular-XRXI3I6Li01BKofiOc5wtlZ2di8HDIkhdTo3j6zbXWjgevT5.woff2';
import NunitoCyrillic from './Nunito/Nunito-Regular-XRXI3I6Li01BKofiOc5wtlZ2di8HDIkhdTA3j6zbXWjgevT5.woff2';
import NunitoCyrillicExt from './Nunito/Nunito-Regular-XRXI3I6Li01BKofiOc5wtlZ2di8HDIkhdTk3j6zbXWjgevT5.woff2';
import NunitoVietnamese from './Nunito/Nunito-Regular-XRXI3I6Li01BKofiOc5wtlZ2di8HDIkhdTs3j6zbXWjgevT5.woff2';

import ComicShannsLatin from './ComicShanns/ComicShanns-Regular-279a7b317d12eb88de06167bd672b4b4.woff2';
import ComicShannsLatinExt from './ComicShanns/ComicShanns-Regular-fcb0fc02dcbee4c9846b3e2508668039.woff2';
import ComicShannsMisc1 from './ComicShanns/ComicShanns-Regular-dc6a8806fa96795d7b3be5026f989a17.woff2';
import ComicShannsMisc2 from './ComicShanns/ComicShanns-Regular-6e066e8de2ac57ea9283adb9c24d7f0c.woff2';

interface FontDef {
  family: string;
  uri: string;
  descriptors?: FontFaceDescriptors;
}

const FONT_DEFS: FontDef[] = [
  // Excalifont (hand-drawn, default)
  { family: 'Excalifont', uri: ExcalifontLatin, descriptors: { unicodeRange: 'U+20-7e,U+a0-a3,U+a5-a6,U+a8-ab,U+ad-b1,U+b4,U+b6-b8,U+ba-ff,U+131,U+152-153,U+2bc,U+2c6,U+2da,U+2dc,U+304,U+308,U+2013-2014,U+2018-201a,U+201c-201e,U+2020,U+2022,U+2024-2026,U+2030,U+2039-203a,U+20ac,U+2122,U+2212' } },
  { family: 'Excalifont', uri: ExcalifontLatinExt, descriptors: { unicodeRange: 'U+100-130,U+132-137,U+139-149,U+14c-151,U+154-17e,U+192,U+1fc-1ff,U+218-21b,U+237,U+1e80-1e85,U+1ef2-1ef3,U+2113' } },
  { family: 'Excalifont', uri: ExcalifontCyrillic, descriptors: { unicodeRange: 'U+400-45f,U+490-491,U+2116' } },
  { family: 'Excalifont', uri: ExcalifontGreek, descriptors: { unicodeRange: 'U+37e,U+384-38a,U+38c,U+38e-393,U+395-3a1,U+3a3-3a8,U+3aa-3cf,U+3d7' } },
  { family: 'Excalifont', uri: ExcalifontMisc1, descriptors: { unicodeRange: 'U+2c7,U+2d8-2d9,U+2db,U+2dd,U+302,U+306-307,U+30a-30c,U+326-328,U+212e,U+2211,U+fb01-fb02' } },
  { family: 'Excalifont', uri: ExcalifontMisc2, descriptors: { unicodeRange: 'U+462-463,U+472-475,U+4d8-4d9,U+4e2-4e3,U+4e6-4e9,U+4ee-4ef' } },
  { family: 'Excalifont', uri: ExcalifontDiacritics, descriptors: { unicodeRange: 'U+300-301,U+303' } },

  // Virgil (legacy hand-drawn, backwards compat)
  { family: 'Virgil', uri: VirgilRegular },

  // Nunito (normal / sans-serif)
  { family: 'Nunito', uri: NunitoLatin, descriptors: { weight: '500' } },
  { family: 'Nunito', uri: NunitoLatinExt, descriptors: { weight: '500' } },
  { family: 'Nunito', uri: NunitoCyrillic, descriptors: { weight: '500' } },
  { family: 'Nunito', uri: NunitoCyrillicExt, descriptors: { weight: '500' } },
  { family: 'Nunito', uri: NunitoVietnamese, descriptors: { weight: '500' } },

  // Comic Shanns (code / monospace)
  { family: 'Comic Shanns', uri: ComicShannsLatin, descriptors: { unicodeRange: 'U+20-7e,U+a1-a6,U+a8,U+ab-ac,U+af-b1,U+b4,U+b8,U+bb-bc,U+bf-cf,U+d1-d7,U+d9-de,U+e0-ef,U+f1-f7,U+f9-ff,U+131,U+152-153,U+2c6,U+2da,U+2dc,U+2013-2014,U+2018-201a,U+201c-201d,U+2020-2022,U+2026,U+2039-203a,U+2044,U+20ac,U+2191,U+2193,U+2212' } },
  { family: 'Comic Shanns', uri: ComicShannsLatinExt, descriptors: { unicodeRange: 'U+100-10f,U+112-125,U+128-130,U+134-137,U+139-13c,U+141-148,U+14c-151,U+154-161,U+164-165,U+168-17f,U+1bf,U+1f7,U+218-21b,U+237,U+1e80-1e85,U+1ef2-1ef3,U+a75b' } },
  { family: 'Comic Shanns', uri: ComicShannsMisc1, descriptors: { unicodeRange: 'U+2c7,U+2d8-2d9,U+2db,U+2dd,U+315,U+2190,U+2192,U+2200,U+2203-2204,U+2264-2265,U+f6c3' } },
  { family: 'Comic Shanns', uri: ComicShannsMisc2, descriptors: { unicodeRange: 'U+3bb' } },
];

let _loaded = false;

export async function loadDrawFonts(): Promise<void> {
  if (_loaded) return;
  _loaded = true;

  const promises: Promise<FontFace>[] = [];

  for (const def of FONT_DEFS) {
    try {
      const face = new FontFace(
        def.family,
        `url(${def.uri}) format('woff2')`,
        {
          display: 'swap',
          style: 'normal',
          weight: '400',
          ...def.descriptors,
        },
      );
      document.fonts.add(face);
      promises.push(face.load());
    } catch {
      // skip individual font face errors
    }
  }

  await Promise.allSettled(promises);
}
