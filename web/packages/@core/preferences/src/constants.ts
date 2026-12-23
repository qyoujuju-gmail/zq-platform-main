import type {
  BuiltinThemeType,
  LightBackgroundType,
  TimezoneOption,
} from '@vben-core/typings';

interface BuiltinThemePreset {
  color: string;
  darkPrimaryColor?: string;
  primaryColor?: string;
  type: BuiltinThemeType;
}

interface LightBackgroundPreset {
  angle: number;
  from: string;
  to: string;
  type: LightBackgroundType;
}

const BUILT_IN_THEME_PRESETS: BuiltinThemePreset[] = [
  {
    color: 'hsl(212 100% 45%)',
    type: 'default',
  },
  {
    color: 'hsl(245 82% 67%)',
    type: 'violet',
  },
  {
    color: 'hsl(347 77% 60%)',
    type: 'pink',
  },
  {
    color: 'hsl(42 84% 61%)',
    type: 'yellow',
  },
  {
    color: 'hsl(231 98% 65%)',
    type: 'sky-blue',
  },
  {
    color: 'hsl(161 90% 43%)',
    type: 'green',
  },
  {
    color: 'hsl(240 5% 26%)',
    darkPrimaryColor: 'hsl(0 0% 98%)',
    primaryColor: 'hsl(240 5.9% 10%)',
    type: 'zinc',
  },

  {
    color: 'hsl(181 84% 32%)',
    type: 'deep-green',
  },

  {
    color: 'hsl(211 91% 39%)',
    type: 'deep-blue',
  },
  {
    color: 'hsl(18 89% 40%)',
    type: 'orange',
  },
  {
    color: 'hsl(0 75% 42%)',
    type: 'rose',
  },

  {
    color: 'hsl(0 0% 25%)',
    darkPrimaryColor: 'hsl(0 0% 98%)',
    primaryColor: 'hsl(240 5.9% 10%)',
    type: 'neutral',
  },
  {
    color: 'hsl(215 25% 27%)',
    darkPrimaryColor: 'hsl(0 0% 98%)',
    primaryColor: 'hsl(240 5.9% 10%)',
    type: 'slate',
  },
  {
    color: 'hsl(217 19% 27%)',
    darkPrimaryColor: 'hsl(0 0% 98%)',
    primaryColor: 'hsl(240 5.9% 10%)',
    type: 'gray',
  },
  {
    color: '',
    type: 'custom',
  },
];

/**
 * 时区选项
 */
const DEFAULT_TIME_ZONE_OPTIONS: TimezoneOption[] = [
  {
    offset: -5,
    timezone: 'America/New_York',
    label: 'America/New_York(GMT-5)',
  },
  {
    offset: 0,
    timezone: 'Europe/London',
    label: 'Europe/London(GMT0)',
  },
  {
    offset: 8,
    timezone: 'Asia/Shanghai',
    label: 'Asia/Shanghai(GMT+8)',
  },
  {
    offset: 9,
    timezone: 'Asia/Tokyo',
    label: 'Asia/Tokyo(GMT+9)',
  },
  {
    offset: 9,
    timezone: 'Asia/Seoul',
    label: 'Asia/Seoul(GMT+9)',
  },
];

/**
 * 浅色背景预设（带透明度，叠在 --background-deep 上形成柔和层次）
 * 色值参考 Linear / Arc / Notion 等主流产品的低饱和 pastel wash
 */
const BUILT_IN_LIGHT_BACKGROUND_PRESETS: LightBackgroundPreset[] = [
  {
    angle: 135,
    from: '',
    to: '',
    type: 'default',
  },
  {
    angle: 155,
    from: '#42D0F02B',
    to: '#E85E3029',
    type: 'cyan-coral',
  },
  {
    angle: 135,
    from: 'hsla(214, 56%, 96%, 0.72)',
    to: 'hsla(218, 42%, 90%, 0.58)',
    type: 'soft-blue',
  },
  {
    angle: 160,
    from: 'hsla(198, 72%, 95%, 0.7)',
    to: 'hsla(188, 48%, 88%, 0.55)',
    type: 'cool-sky',
  },
  {
    angle: 120,
    from: 'hsla(208, 78%, 94%, 0.68)',
    to: 'hsla(328, 68%, 93%, 0.55)',
    type: 'blue-pink',
  },
  {
    angle: 125,
    from: 'hsla(210, 72%, 94%, 0.68)',
    to: 'hsla(4, 68%, 93%, 0.55)',
    type: 'blue-red',
  },
  {
    angle: 140,
    from: 'hsla(42, 78%, 95%, 0.7)',
    to: 'hsla(348, 62%, 93%, 0.55)',
    type: 'sunrise',
  },
  {
    angle: 155,
    from: 'hsla(22, 82%, 95%, 0.7)',
    to: 'hsla(278, 48%, 92%, 0.55)',
    type: 'sunset-glow',
  },
  {
    angle: 135,
    from: 'hsla(258, 48%, 96%, 0.72)',
    to: 'hsla(276, 38%, 91%, 0.56)',
    type: 'lavender',
  },
  {
    angle: 165,
    from: 'hsla(182, 58%, 93%, 0.68)',
    to: 'hsla(268, 48%, 93%, 0.55)',
    type: 'aurora',
  },
  {
    angle: 145,
    from: 'hsla(24, 62%, 96%, 0.72)',
    to: 'hsla(12, 52%, 91%, 0.56)',
    type: 'peach',
  },
  {
    angle: 150,
    from: 'hsla(158, 42%, 95%, 0.7)',
    to: 'hsla(148, 36%, 89%, 0.55)',
    type: 'mint',
  },
  {
    angle: 150,
    from: 'hsla(198, 58%, 94%, 0.7)',
    to: 'hsla(168, 46%, 90%, 0.55)',
    type: 'ocean-breeze',
  },
  {
    angle: 140,
    from: 'hsla(338, 48%, 96%, 0.72)',
    to: 'hsla(348, 38%, 91%, 0.56)',
    type: 'rose-mist',
  },
  {
    angle: 135,
    from: 'hsla(48, 68%, 95%, 0.7)',
    to: 'hsla(34, 52%, 91%, 0.55)',
    type: 'lemon-cream',
  },
  {
    angle: 135,
    from: 'hsla(210, 42%, 96%, 0.72)',
    to: 'hsla(210, 32%, 91%, 0.56)',
    type: 'custom',
  },
];

/**
 * 深色背景预设（同 type 名、低明度 wash，alpha 约 0.35–0.55，避免洗白）
 */
const BUILT_IN_DARK_BACKGROUND_PRESETS: LightBackgroundPreset[] = [
  {
    angle: 135,
    from: '',
    to: '',
    type: 'default',
  },
  {
    angle: 155,
    from: 'hsla(192, 72%, 32%, 0.45)',
    to: 'hsla(18, 70%, 36%, 0.4)',
    type: 'cyan-coral',
  },
  {
    angle: 135,
    from: 'hsla(214, 45%, 28%, 0.5)',
    to: 'hsla(218, 38%, 18%, 0.42)',
    type: 'soft-blue',
  },
  {
    angle: 160,
    from: 'hsla(198, 55%, 26%, 0.48)',
    to: 'hsla(188, 42%, 20%, 0.4)',
    type: 'cool-sky',
  },
  {
    angle: 120,
    from: 'hsla(208, 55%, 28%, 0.48)',
    to: 'hsla(328, 45%, 28%, 0.4)',
    type: 'blue-pink',
  },
  {
    angle: 125,
    from: 'hsla(210, 52%, 28%, 0.48)',
    to: 'hsla(4, 50%, 30%, 0.4)',
    type: 'blue-red',
  },
  {
    angle: 140,
    from: 'hsla(42, 55%, 28%, 0.48)',
    to: 'hsla(348, 45%, 28%, 0.4)',
    type: 'sunrise',
  },
  {
    angle: 155,
    from: 'hsla(22, 58%, 30%, 0.48)',
    to: 'hsla(278, 38%, 28%, 0.4)',
    type: 'sunset-glow',
  },
  {
    angle: 135,
    from: 'hsla(258, 35%, 28%, 0.5)',
    to: 'hsla(276, 30%, 20%, 0.42)',
    type: 'lavender',
  },
  {
    angle: 165,
    from: 'hsla(182, 45%, 26%, 0.48)',
    to: 'hsla(268, 38%, 28%, 0.4)',
    type: 'aurora',
  },
  {
    angle: 145,
    from: 'hsla(24, 48%, 28%, 0.5)',
    to: 'hsla(12, 42%, 22%, 0.42)',
    type: 'peach',
  },
  {
    angle: 150,
    from: 'hsla(158, 35%, 26%, 0.48)',
    to: 'hsla(148, 30%, 20%, 0.4)',
    type: 'mint',
  },
  {
    angle: 150,
    from: 'hsla(198, 45%, 26%, 0.48)',
    to: 'hsla(168, 38%, 22%, 0.4)',
    type: 'ocean-breeze',
  },
  {
    angle: 140,
    from: 'hsla(338, 38%, 28%, 0.5)',
    to: 'hsla(348, 32%, 22%, 0.42)',
    type: 'rose-mist',
  },
  {
    angle: 135,
    from: 'hsla(48, 45%, 28%, 0.48)',
    to: 'hsla(34, 40%, 22%, 0.4)',
    type: 'lemon-cream',
  },
  {
    angle: 135,
    from: 'hsla(210, 30%, 22%, 0.48)',
    to: 'hsla(210, 25%, 16%, 0.4)',
    type: 'custom',
  },
];

export const COLOR_PRESETS = [...BUILT_IN_THEME_PRESETS].slice(0, 7);

export {
  BUILT_IN_DARK_BACKGROUND_PRESETS,
  BUILT_IN_LIGHT_BACKGROUND_PRESETS,
  BUILT_IN_THEME_PRESETS,
  DEFAULT_TIME_ZONE_OPTIONS,
};

export type { BuiltinThemePreset, LightBackgroundPreset };
