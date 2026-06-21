# COMPONENTS DIRECTORY

**Generated:** 2026-03-23
**Scope:** `dentvision/src/components/`

## OVERVIEW

Three Vue 3 components handling file input, 3D rendering, and viewer controls.

## WHERE TO LOOK

| Component | Purpose | Key Details |
|-----------|---------|-------------|
| `NiiViewer.vue` | Core Niivue canvas integration | Manages Niivue instance lifecycle, volume loading/cleanup, 3D render updates via `setRenderAzimuthElevation` |
| `FileUpload.vue` | Drag-drop + click file picker | Validates `.nii`/`.nii.gz` extensions, emits `file-selected` with raw `File` object |
| `Toolbar.vue` | Azimuth/elevation sliders | Stateless, controlled via props; emits change events for parent to handle |

## DATA FLOW

```
FileUpload → emits file-selected
     ↓
App.vue (holds file, azimuth, elevation state)
     ↓
NiiViewer ← receives file + rotation props
Toolbar ← receives rotation props, emits changes
```

Parent owns all state. Components never communicate directly.

## CONVENTIONS

- **Niivue instance**: Stored as `let nv` (not ref), cleaned up in `onBeforeUnmount`
- **Expose pattern**: `NiiViewer` exposes `resetView()` via `defineExpose` for parent access
- **File validation**: Extension check only (no MIME type), done in `FileUpload` before emit
- **Loading state**: `NiiViewer` manages its own `isLoading` ref internally
- **Event naming**: kebab-case (`file-selected`, `azimuth-change`, `reset-view`)
- **Hidden inputs**: `FileUpload` uses hidden `<input>` triggered via ref click, not label

## GOTCHAS

- Niivue `logLevel: 'error'` suppresses console noise, don't remove
- `multiplanarLayout: 2` is grid mode, changing breaks the 2x2 view
- Volume cleanup uses `while` loop with `removeVolumeByIndex(0)` not `removeAllVolumes`
- Toolbar hidden when `hasFile` is false, not conditionally rendered by parent route
