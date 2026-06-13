# Image Tokens

Reference mood: soft frosted glass interface, off-white editorial SaaS layout, translucent panels, thin borders, gentle mint and peach tinting, airy spacing.

## Visual Personality

- Tone: calm, premium, quiet, helpful
- Surface: frosted glass, translucent white, soft raised panels
- Layout: wide editorial work surface with a fixed input rail and horizontally scannable report cards
- Density: practical dashboard, not a landing page
- Accent: mint for action and intelligence, peach for caution or warmth, ink black for confidence

## Color Tokens

```css
:root {
  --color-canvas: #f2f0ec;
  --color-canvas-soft: #faf8f4;
  --color-ink: #181b1c;
  --color-ink-soft: #303536;
  --color-muted: #767874;
  --color-hairline: rgba(44, 54, 52, 0.14);
  --color-glass: rgba(255, 255, 255, 0.58);
  --color-glass-strong: rgba(255, 255, 255, 0.76);
  --color-field: rgba(255, 255, 255, 0.5);
  --color-mint: #78beb4;
  --color-mint-deep: #337f76;
  --color-mint-ink: #174d48;
  --color-peach: #e8b6aa;
  --color-peach-ink: #8f4d44;
  --color-blue: #527eaf;
}
```

## Glass Tokens

```css
:root {
  --glass-blur: blur(22px) saturate(1.12);
  --glass-border: 1px solid rgba(255, 255, 255, 0.72);
  --glass-inset: inset 0 1px 0 rgba(255, 255, 255, 0.84);
  --shadow-float: 0 24px 70px rgba(30, 42, 40, 0.12);
  --shadow-soft: 0 14px 34px rgba(33, 43, 41, 0.1);
  --shadow-mint: 0 10px 28px rgba(120, 190, 180, 0.24);
  --shadow-peach: 0 10px 28px rgba(232, 182, 170, 0.22);
}
```

## Radius Tokens

```css
:root {
  --radius-control: 999px;
  --radius-card: 24px;
  --radius-panel: 28px;
  --radius-shell: 32px;
}
```

## Typography Tokens

```css
:root {
  --font-sans: "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
  --text-xs: 12px;
  --text-sm: 13px;
  --text-md: 15px;
  --text-lg: 18px;
  --text-xl: 24px;
  --text-hero: 38px;
  --leading-tight: 1.12;
  --leading-body: 1.55;
}
```

## Component Tokens

- Shell: off-white canvas, thin border, very soft floating shadow
- Input rail: translucent glass panel, sticky on desktop
- Form fields: transparent glass fill, subtle inner highlight, rounded but practical
- Primary action: mint capsule button with raised mint shadow
- Status: compact glass strip with source and persona counts
- Report header: large text block with compact score capsule
- Debate cards: glass cards with quiet top metadata and readable body copy
- Badges: pill chips with translucent mint or neutral fill
- Risk state: peach tint, restrained text color
- Knowledge items: separated by hairline, no heavy framing

## Interaction Tokens

```css
:root {
  --focus-ring: 0 0 0 4px rgba(120, 190, 180, 0.28);
  --motion-fast: 160ms ease;
}
```

## Implementation Notes

- Keep the app usable first: the first screen remains the actual validation tool.
- Avoid decorative blobs; tinting should come from glass surfaces and gentle gradients inside components.
- Do not over-round tiny controls beyond pill buttons and badges.
- Use high contrast ink for Korean body text so the glass style stays readable.
