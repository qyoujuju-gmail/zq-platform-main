import { defineConfig } from 'unocss'
import { presetApplet, presetRemRpx } from 'unocss-applet'

export default defineConfig({
  presets: [
    presetApplet(),
    presetRemRpx({
      baseFontSize: 4,
    }),
  ],
  shortcuts: {
    'flex-center': 'flex items-center justify-center',
    'flex-between': 'flex items-center justify-between',
    'flex-col-center': 'flex flex-col items-center justify-center',
  },
  rules: [],
  theme: {
    colors: {
      primary: 'var(--color-primary)',
      'primary-light': 'var(--color-primary-light)',
      'primary-dark': 'var(--color-primary-dark)',
      success: 'var(--color-success)',
      warning: 'var(--color-warning)',
      error: 'var(--color-error)',
      info: 'var(--color-info)',
      'text-primary': 'var(--color-text-primary)',
      'text-regular': 'var(--color-text-regular)',
      'text-secondary': 'var(--color-text-secondary)',
      'text-placeholder': 'var(--color-text-placeholder)',
      'bg-page': 'var(--color-bg-page)',
      'bg-card': 'var(--color-bg-card)',
      'bg-input': 'var(--color-bg-input)',
      'border-base': 'var(--color-border)',
    },
  },
})
