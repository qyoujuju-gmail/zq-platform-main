<script lang="ts" setup>
import { onMounted, onUnmounted, ref, useId, watch } from 'vue';

import gsap from 'gsap';

export type AssistantMascotMood =
  | 'dragging'
  | 'hover'
  | 'idle'
  | 'thinking'
  | 'wave';

const props = withDefaults(
  defineProps<{
    mood?: AssistantMascotMood;
    /** 为 false 时只渲染静态造型，避免历史消息列表里跑多套循环动画 */
    animated?: boolean;
  }>(),
  { mood: 'idle', animated: true },
);

defineOptions({ name: 'AssistantMascot' });

const uid = useId().replace(/:/g, '');
const bodyGradId = `am-body-${uid}`;
const faceGradId = `am-face-${uid}`;
const tipGradId = `am-tip-${uid}`;
const glowId = `am-glow-${uid}`;

const rootRef = ref<SVGSVGElement | null>(null);

let master: gsap.core.Timeline | null = null;
let blinkTween: gsap.core.Tween | null = null;
let glanceTween: gsap.core.Tween | null = null;
let reducedMotion = false;
let motionQuery: MediaQueryList | null = null;
let wavePlaying = false;

function prefersReducedMotion() {
  if (typeof window === 'undefined' || !window.matchMedia) return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function killLoops() {
  master?.kill();
  master = null;
  blinkTween?.kill();
  blinkTween = null;
  glanceTween?.kill();
  glanceTween = null;
  if (rootRef.value) {
    // 含 thinking 点点等脱离 master 的循环
    gsap.killTweensOf(rootRef.value.querySelectorAll('[data-anim]'));
  }
}

function killAll() {
  killLoops();
  if (rootRef.value) {
    gsap.killTweensOf(rootRef.value.querySelectorAll('[data-anim]'));
    gsap.killTweensOf(rootRef.value);
  }
}

function q(selector: string) {
  return rootRef.value?.querySelector(selector) as Element | null;
}

function qAll(selector: string) {
  return rootRef.value
    ? Array.from(rootRef.value.querySelectorAll(selector))
    : [];
}

function softReset(duration = 0.28) {
  gsap.set(q('[data-anim="body"]'), { transformOrigin: '32px 42px' });
  gsap.set(q('[data-anim="antenna"]'), { transformOrigin: '32px 12px' });
  gsap.set(q('[data-anim="antenna-tip"]'), { transformOrigin: 'center' });
  gsap.set(qAll('[data-anim="eye"]'), { transformOrigin: 'center' });
  gsap.set(q('[data-anim="arm-l"]'), { transformOrigin: '20px 40px' });
  gsap.set(q('[data-anim="arm-r"]'), { transformOrigin: '44px 40px' });
  gsap.set(q('[data-anim="mouth"]'), { transformOrigin: 'center' });

  const pose = {
    body: { y: 0, x: 0, rotate: 0, scaleX: 1, scaleY: 1 },
    antenna: { rotate: 0 },
    tip: { scale: 1 },
    eyes: { scaleY: 1 },
    pupils: { x: 0, y: 0 },
    armL: { rotate: 0 },
    armR: { rotate: 0 },
    dots: { opacity: 0, y: 0, scale: 1 },
    sparks: { opacity: 0, scale: 0 },
    shadow: { scaleX: 1, opacity: 0.26 },
    mouth: { scaleX: 1 },
  };

  if (reducedMotion || duration <= 0) {
    gsap.set(q('[data-anim="body"]'), pose.body);
    gsap.set(q('[data-anim="antenna"]'), pose.antenna);
    gsap.set(q('[data-anim="antenna-tip"]'), pose.tip);
    gsap.set(qAll('[data-anim="eye"]'), pose.eyes);
    gsap.set(qAll('[data-anim="pupil"]'), pose.pupils);
    gsap.set(q('[data-anim="arm-l"]'), pose.armL);
    gsap.set(q('[data-anim="arm-r"]'), pose.armR);
    gsap.set(qAll('[data-anim="dot"]'), pose.dots);
    gsap.set(qAll('[data-anim="spark"]'), pose.sparks);
    gsap.set(q('[data-anim="shadow"]'), pose.shadow);
    gsap.set(q('[data-anim="mouth"]'), pose.mouth);
    return;
  }

  const ease = 'power2.out';
  gsap.to(q('[data-anim="body"]'), { ...pose.body, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="antenna"]'), { ...pose.antenna, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="antenna-tip"]'), { ...pose.tip, duration, ease, overwrite: 'auto' });
  gsap.to(qAll('[data-anim="eye"]'), { ...pose.eyes, duration, ease, overwrite: 'auto' });
  gsap.to(qAll('[data-anim="pupil"]'), { ...pose.pupils, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="arm-l"]'), { ...pose.armL, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="arm-r"]'), { ...pose.armR, duration, ease, overwrite: 'auto' });
  gsap.to(qAll('[data-anim="dot"]'), { ...pose.dots, duration, ease, overwrite: 'auto' });
  gsap.to(qAll('[data-anim="spark"]'), { ...pose.sparks, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="shadow"]'), { ...pose.shadow, duration, ease, overwrite: 'auto' });
  gsap.to(q('[data-anim="mouth"]'), { ...pose.mouth, duration, ease, overwrite: 'auto' });
}

function startBlink() {
  const eyes = qAll('[data-anim="eye"]');
  if (!eyes.length || reducedMotion) return;
  const blink = () => {
    blinkTween = gsap.to(eyes, {
      scaleY: 0.1,
      duration: 0.07,
      yoyo: true,
      repeat: 1,
      ease: 'power1.inOut',
      onComplete: () => {
        // 偶尔连眨两次
        const next = Math.random() > 0.82 ? 0.16 : 2.2 + Math.random() * 2.8;
        blinkTween = gsap.delayedCall(next, blink);
      },
    });
  };
  blinkTween = gsap.delayedCall(1.2 + Math.random(), blink);
}

function startGlance() {
  const pupils = qAll('[data-anim="pupil"]');
  if (!pupils.length || reducedMotion) return;
  const glance = () => {
    const x = (Math.random() > 0.5 ? 1 : -1) * (0.6 + Math.random() * 0.7);
    const y = (Math.random() - 0.5) * 0.8;
    glanceTween = gsap
      .timeline({
        onComplete: () => {
          glanceTween = gsap.delayedCall(2.8 + Math.random() * 3.5, glance);
        },
      })
      .to(pupils, { x, y, duration: 0.28, ease: 'power2.out' })
      .to(pupils, { x: 0, y: 0, duration: 0.35, ease: 'power2.inOut' }, '+=0.55');
  };
  glanceTween = gsap.delayedCall(2 + Math.random() * 2, glance);
}

function playIdle() {
  softReset(0.32);
  if (reducedMotion) return;
  master = gsap.timeline({ repeat: -1, yoyo: true });
  master
    .to(
      q('[data-anim="body"]'),
      { y: -2.8, duration: 1.45, ease: 'sine.inOut' },
      0,
    )
    .to(
      q('[data-anim="shadow"]'),
      { scaleX: 0.84, opacity: 0.18, duration: 1.45, ease: 'sine.inOut' },
      0,
    )
    .to(
      q('[data-anim="antenna"]'),
      { rotate: 7, duration: 1.45, ease: 'sine.inOut' },
      0,
    )
    .to(
      q('[data-anim="antenna-tip"]'),
      { scale: 1.08, duration: 1.45, ease: 'sine.inOut' },
      0,
    );
  startBlink();
  startGlance();
}

function playHover() {
  softReset(0.2);
  if (reducedMotion) {
    gsap.set(q('[data-anim="body"]'), { y: -2 });
    return;
  }
  // 手臂保持自然下垂，不做招手
  gsap.to(q('[data-anim="arm-l"]'), { rotate: 0, duration: 0.2, overwrite: 'auto' });
  gsap.to(q('[data-anim="arm-r"]'), { rotate: 0, duration: 0.2, overwrite: 'auto' });
  gsap.to(qAll('[data-anim="pupil"]'), {
    y: 0.55,
    duration: 0.22,
    ease: 'power2.out',
    overwrite: 'auto',
  });
  gsap.to(q('[data-anim="mouth"]'), {
    scaleX: 1.12,
    duration: 0.22,
    ease: 'power2.out',
    transformOrigin: 'center',
  });
  gsap.to(q('[data-anim="antenna-tip"]'), {
    scale: 1.16,
    duration: 0.5,
    ease: 'sine.inOut',
    yoyo: true,
    repeat: -1,
    overwrite: 'auto',
  });

  // 循环点头：低头 → 抬头 → 微顿
  master = gsap.timeline({ repeat: -1, delay: 0.08 });
  master
    .to(q('[data-anim="body"]'), {
      rotate: 12,
      y: 1.2,
      duration: 0.28,
      ease: 'power2.inOut',
      transformOrigin: '32px 42px',
    })
    .to(
      q('[data-anim="shadow"]'),
      { scaleX: 1.06, opacity: 0.22, duration: 0.28, ease: 'power2.inOut' },
      '<',
    )
    .to(
      q('[data-anim="antenna"]'),
      { rotate: 10, duration: 0.28, ease: 'power2.inOut' },
      '<',
    )
    .to(q('[data-anim="body"]'), {
      rotate: -2,
      y: -3,
      duration: 0.32,
      ease: 'power2.out',
    })
    .to(
      q('[data-anim="shadow"]'),
      { scaleX: 0.9, opacity: 0.2, duration: 0.32, ease: 'power2.out' },
      '<',
    )
    .to(
      q('[data-anim="antenna"]'),
      { rotate: -4, duration: 0.32, ease: 'power2.out' },
      '<',
    )
    .to(q('[data-anim="body"]'), {
      rotate: 0,
      y: -2,
      duration: 0.22,
      ease: 'sine.out',
    })
    .to({}, { duration: 0.55 });

  startBlink();
}

function playThinking() {
  softReset(0.22);
  gsap.set(qAll('[data-anim="dot"]'), { opacity: 0.2, scale: 0.7 });
  if (reducedMotion) {
    gsap.set(qAll('[data-anim="dot"]'), { opacity: 0.9, scale: 1 });
    return;
  }
  gsap.to(qAll('[data-anim="pupil"]'), {
    y: -0.4,
    duration: 0.25,
    ease: 'power2.out',
  });
  gsap.to(q('[data-anim="mouth"]'), {
    scaleX: 0.72,
    duration: 0.25,
    transformOrigin: 'center',
  });
  master = gsap.timeline({ repeat: -1, yoyo: true });
  master
    .to(
      q('[data-anim="body"]'),
      { y: -1.8, duration: 0.65, ease: 'sine.inOut' },
      0,
    )
    .to(
      q('[data-anim="antenna"]'),
      { rotate: 16, duration: 0.45, ease: 'sine.inOut' },
      0,
    )
    .to(
      q('[data-anim="antenna-tip"]'),
      { scale: 1.4, duration: 0.4, ease: 'sine.inOut' },
      0,
    );

  qAll('[data-anim="dot"]').forEach((dot, i) => {
    gsap.to(dot, {
      opacity: 1,
      y: -3,
      scale: 1.05,
      duration: 0.38,
      ease: 'sine.inOut',
      yoyo: true,
      repeat: -1,
      delay: i * 0.16,
      overwrite: 'auto',
    });
  });
}

function playDragging() {
  softReset(0.12);
  gsap.to(q('[data-anim="body"]'), {
    rotate: 10,
    y: -1,
    scaleX: 1.04,
    scaleY: 0.96,
    duration: 0.18,
    ease: 'power2.out',
  });
  gsap.to(q('[data-anim="shadow"]'), {
    scaleX: 1.16,
    opacity: 0.16,
    duration: 0.18,
  });
  gsap.to(qAll('[data-anim="eye"]'), {
    scaleY: 1.12,
    duration: 0.18,
  });
  if (reducedMotion) return;
  master = gsap.timeline({ repeat: -1, yoyo: true });
  master.to(q('[data-anim="antenna"]'), {
    rotate: -14,
    duration: 0.2,
    ease: 'sine.inOut',
  });
}

function playWave() {
  if (wavePlaying) return;
  wavePlaying = true;
  killLoops();
  softReset(0.1);
  if (reducedMotion) {
    wavePlaying = false;
    applyMood(props.mood === 'wave' ? 'idle' : props.mood);
    return;
  }
  master = gsap
    .timeline({
      onComplete: () => {
        wavePlaying = false;
        if (props.mood === 'wave') return;
        applyMood(props.mood);
      },
    })
    .to(q('[data-anim="body"]'), {
      y: -3,
      rotate: -8,
      duration: 0.18,
      ease: 'power2.out',
    })
    .to(
      q('[data-anim="arm-r"]'),
      { rotate: -58, duration: 0.16, ease: 'back.out(2)' },
      0,
    )
    .to(q('[data-anim="arm-r"]'), {
      rotate: -18,
      duration: 0.14,
      yoyo: true,
      repeat: 3,
      ease: 'sine.inOut',
    })
    .to(
      q('[data-anim="antenna-tip"]'),
      { scale: 1.35, duration: 0.2, yoyo: true, repeat: 1 },
      0,
    )
    .to(
      qAll('[data-anim="spark"]'),
      { opacity: 1, scale: 1, duration: 0.2, stagger: 0.05 },
      0.05,
    )
    .to(qAll('[data-anim="spark"]'), { opacity: 0, scale: 0.2, duration: 0.25 }, '+=0.05');
}

function playEntrance() {
  const root = rootRef.value;
  if (!root) return;
  if (reducedMotion) {
    gsap.set(root, { opacity: 1, scale: 1 });
    return;
  }
  gsap.fromTo(
    root,
    { opacity: 0, scale: 0.55, y: 10 },
    {
      opacity: 1,
      scale: 1,
      y: 0,
      duration: 0.45,
      ease: 'back.out(1.7)',
      transformOrigin: '50% 80%',
    },
  );
}

/** 点击瞬间的挤压反馈（FAB 即将消失前仍可见） */
function playTap() {
  if (reducedMotion) return;
  const body = q('[data-anim="body"]');
  if (!body) return;
  gsap
    .timeline()
    .to(body, {
      scaleX: 1.08,
      scaleY: 0.9,
      y: 1,
      duration: 0.08,
      ease: 'power2.in',
    })
    .to(body, {
      scaleX: 0.96,
      scaleY: 1.06,
      y: -4,
      duration: 0.16,
      ease: 'back.out(2)',
    });
  gsap.to(q('[data-anim="arm-r"]'), {
    rotate: -40,
    duration: 0.16,
    ease: 'power2.out',
  });
}

function applyMood(mood: AssistantMascotMood) {
  if (!props.animated) {
    killLoops();
    softReset(0);
    return;
  }
  if (wavePlaying && mood !== 'wave') return;
  killLoops();
  switch (mood) {
    case 'hover':
      playHover();
      break;
    case 'thinking':
      playThinking();
      break;
    case 'dragging':
      playDragging();
      break;
    case 'wave':
      playWave();
      break;
    default:
      playIdle();
  }
}

function onMotionChange() {
  reducedMotion = prefersReducedMotion();
  applyMood(props.mood);
}

onMounted(() => {
  reducedMotion = prefersReducedMotion();
  if (typeof window !== 'undefined' && window.matchMedia) {
    motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    motionQuery.addEventListener('change', onMotionChange);
  }
  if (props.animated) {
    playEntrance();
  } else if (rootRef.value) {
    gsap.set(rootRef.value, { opacity: 1, scale: 1 });
  }
  applyMood(props.mood);
});

onUnmounted(() => {
  killAll();
  motionQuery?.removeEventListener('change', onMotionChange);
});

watch(
  () => [props.mood, props.animated] as const,
  () => applyMood(props.mood),
);

defineExpose({ playTap, playWave, playEntrance });
</script>

<template>
  <svg
    ref="rootRef"
    class="assistant-mascot"
    viewBox="0 0 64 64"
    width="64"
    height="64"
    aria-hidden="true"
    focusable="false"
  >
    <defs>
      <linearGradient
        :id="bodyGradId"
        x1="14"
        y1="12"
        x2="50"
        y2="56"
        gradientUnits="userSpaceOnUse"
      >
        <stop stop-color="var(--am-body-top, #6ea0f5)" />
        <stop offset="0.55" stop-color="var(--am-body-mid, #4b7fe0)" />
        <stop offset="1" stop-color="var(--am-body-bottom, #3568c9)" />
      </linearGradient>
      <linearGradient
        :id="faceGradId"
        x1="24"
        y1="26"
        x2="40"
        y2="44"
        gradientUnits="userSpaceOnUse"
      >
        <stop stop-color="#ffffff" />
        <stop offset="1" stop-color="#eaf2ff" />
      </linearGradient>
      <radialGradient :id="tipGradId" cx="50%" cy="40%" r="55%">
        <stop stop-color="#fff8d6" />
        <stop offset="0.55" stop-color="#ffd666" />
        <stop offset="1" stop-color="#f5b942" />
      </radialGradient>
      <filter :id="glowId" x="-40%" y="-40%" width="180%" height="180%">
        <feGaussianBlur stdDeviation="1.2" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>
    </defs>

    <ellipse
      data-anim="shadow"
      cx="32"
      cy="58.5"
      rx="13"
      ry="3"
      fill="rgb(15 23 42 / 32%)"
    />

    <g data-anim="body">
      <!-- antenna -->
      <g data-anim="antenna">
        <path
          d="M32 18.5 V9"
          fill="none"
          stroke="var(--am-line, #2f5fbf)"
          stroke-width="2.3"
          stroke-linecap="round"
        />
        <circle
          data-anim="antenna-tip"
          cx="32"
          cy="6.2"
          r="3.6"
          :fill="`url(#${tipGradId})`"
          :filter="`url(#${glowId})`"
        />
        <!-- sparkles -->
        <path
          data-anim="spark"
          d="M40 8.5l.7 1.7 1.7.7-1.7.7-.7 1.7-.7-1.7-1.7-.7 1.7-.7z"
          fill="#fff4b8"
          opacity="0"
        />
        <path
          data-anim="spark"
          d="M24 10l.55 1.3 1.3.55-1.3.55-.55 1.3-.55-1.3-1.3-.55 1.3-.55z"
          fill="#fff"
          opacity="0"
        />
      </g>

      <!-- arms behind-ish -->
      <path
        data-anim="arm-l"
        d="M19.5 37c-4.2 1.2-7 4.6-6.4 8"
        fill="none"
        :stroke="`url(#${bodyGradId})`"
        stroke-width="3.6"
        stroke-linecap="round"
      />
      <path
        data-anim="arm-r"
        d="M44.5 37c4.2 1.2 7 4.6 6.4 8"
        fill="none"
        :stroke="`url(#${bodyGradId})`"
        stroke-width="3.6"
        stroke-linecap="round"
      />

      <!-- body capsule -->
      <rect
        x="17"
        y="15.5"
        width="30"
        height="35"
        rx="15"
        :fill="`url(#${bodyGradId})`"
      />
      <!-- glossy highlight -->
      <path
        d="M23 21c2.2-3.4 8.5-5.2 13.2-3.8"
        fill="none"
        stroke="rgb(255 255 255 / 42%)"
        stroke-width="2.2"
        stroke-linecap="round"
      />
      <!-- side ear buds -->
      <ellipse cx="16.2" cy="33" rx="2.4" ry="3.4" :fill="`url(#${bodyGradId})`" />
      <ellipse cx="47.8" cy="33" rx="2.4" ry="3.4" :fill="`url(#${bodyGradId})`" />

      <!-- face plate -->
      <rect
        x="22.5"
        y="26"
        width="19"
        height="15.5"
        rx="7.8"
        :fill="`url(#${faceGradId})`"
      />

      <!-- eyes -->
      <g data-anim="eye">
        <ellipse cx="28.2" cy="33.2" rx="2.55" ry="3.15" fill="#1a2438" />
        <circle data-anim="pupil" cx="28.85" cy="32.35" r="0.75" fill="#fff" />
      </g>
      <g data-anim="eye">
        <ellipse cx="35.8" cy="33.2" rx="2.55" ry="3.15" fill="#1a2438" />
        <circle data-anim="pupil" cx="36.45" cy="32.35" r="0.75" fill="#fff" />
      </g>

      <!-- blush -->
      <ellipse cx="24.8" cy="37.6" rx="1.8" ry="1.15" fill="rgb(255 130 150 / 42%)" />
      <ellipse cx="39.2" cy="37.6" rx="1.8" ry="1.15" fill="rgb(255 130 150 / 42%)" />

      <!-- mouth -->
      <path
        data-anim="mouth"
        d="M29.2 39c1.1 1.05 3.5 1.05 4.6 0"
        fill="none"
        stroke="#6b7c93"
        stroke-width="1.25"
        stroke-linecap="round"
      />

      <!-- chest badge -->
      <circle cx="32" cy="46.5" r="2.1" fill="rgb(255 255 255 / 28%)" />
      <circle cx="32" cy="46.5" r="1.05" fill="rgb(255 255 255 / 55%)" />

      <!-- thinking dots -->
      <circle data-anim="dot" cx="45" cy="21.5" r="1.45" fill="#fff" opacity="0" />
      <circle data-anim="dot" cx="49" cy="18.5" r="1.75" fill="#fff" opacity="0" />
      <circle data-anim="dot" cx="53.2" cy="15.2" r="2.05" fill="#fff" opacity="0" />
    </g>
  </svg>
</template>

<style scoped>
.assistant-mascot {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
  transform-origin: 50% 80%;
  --am-body-top: color-mix(in srgb, var(--el-color-primary) 70%, white);
  --am-body-mid: color-mix(in srgb, var(--el-color-primary) 88%, white);
  --am-body-bottom: var(--el-color-primary);
  --am-line: color-mix(in srgb, var(--el-color-primary) 65%, #0f172a);
}
</style>
