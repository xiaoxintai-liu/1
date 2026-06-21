# VIEWS DIRECTORY

**Generated:** 2026-03-23
**Scope:** Page-level route components

## OVERVIEW

Route-level components that orchestrate page layouts and manage cross-component state for each URL path.

## WHERE TO LOOK

| File | Route | Responsibility |
|------|-------|----------------|
| `LandingView.vue` | `/` | Landing page, CTA navigation to `/viewer` |
| `ViewerView.vue` | `/viewer` | Viewer orchestration, file state, toolbar/viewer coordination |

## VIEWERVIEW ARCHITECTURE

Central state hub for the viewer page. Owns these refs:

- `selectedFile: Ref<File | null>` - loaded NIfTI file
- `azimuth: Ref<number>` - 3D camera horizontal angle (default: 120)
- `elevation: Ref<number>` - 3D camera vertical angle (default: 10)
- `viewerRef` - template ref to NiiViewer for imperative `resetView()` calls

### Component Wiring

```
ViewerView (state owner)
  ├── Toolbar        ← receives azimuth/elevation as props, emits changes
  ├── NiiViewer      ← receives file + camera angles, emits loaded/error
  └── FileUpload     ← emits file-selected when no file loaded
```

### Event Flow

1. FileUpload emits `file-selected` -> sets `selectedFile`
2. Toolbar emits `azimuth-change` / `elevation-change` -> updates refs
3. Toolbar emits `reset-view` -> resets refs + calls `viewerRef.resetView()`
4. NiiViewer emits `loaded` / `error` -> logs or alerts user

## LANDINGVIEW NOTES

Minimal landing page. Single action: `router.push('/viewer')` on CTA click. No state management, pure presentation. Feature icons are inline SVGs, not components.

## ADDING NEW VIEWS

1. Create `.vue` file here with `<script setup lang="ts">`
2. Register route in `dentvision/src/router/index.ts`
3. Keep view logic focused on orchestration, extract UI to `components/`
