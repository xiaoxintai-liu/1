# SOURCE DIRECTORY KNOWLEDGE

**Generated:** 2026-03-23
**Scope:** dentvision/src (main application source)

## OVERVIEW

Core application source: entry point, routing, views, and reusable components for DentVision - a CBCT dental imaging and implant planning application.

## STRUCTURE

```
src/
├── main.ts              # App bootstrap (createApp + router)
├── App.vue              # Root layout component
├── style.css            # Global CSS variables and resets
├── router/
│   └── index.ts         # Route definitions (/, /viewer)
├── views/
│   ├── LandingView.vue  # Landing page
│   ├── ViewerView.vue   # Main viewer page (wraps NiiViewer)
│   ├── LoginView.vue    # Login/register page
│   ├── HelpView.vue    # Help page
│   └── DesignView.vue   # Design page
├── components/
│   ├── NiiViewer.vue    # Core Niivue canvas integration
│   ├── Toolbar.vue      # Viewer controls (azimuth, elevation)
│   ├── NavBar.vue       # Navigation bar
│   └── FileUpload.vue   # Drag-and-drop file input
└── assets/
    ├── vue.svg
    ├── vite.svg
    └── hero.png
```

## WHERE TO LOOK

| Task | File | Notes |
|------|------|-------|
| Add new route | `router/index.ts` | Import view, add to routes array |
| Modify viewer behavior | `components/NiiViewer.vue` | Niivue instance lifecycle, props: file/azimuth/elevation |
| Add viewer controls | `components/Toolbar.vue` | Emits update events to parent |
| Change global colors | `style.css` | CSS variables under `:root` |
| Add new page | `views/` | Create .vue file, register in router |
| Shared UI component | `components/` | Reusable across views |

## CONVENTIONS (LOCAL)

- **Component communication**: Parent owns state, passes via props, children emit events up
- **Niivue lifecycle**: Initialize in `onMounted`, cleanup volumes in `onBeforeUnmount`
- **Expose pattern**: Use `defineExpose()` for parent-to-child method calls (e.g., `resetView`)
- **Scoped styles**: Component CSS uses `<style scoped>`, global tokens in `style.css`
- **Asset imports**: Static assets in `assets/`, referenced via relative paths or `@/` alias
- **View structure**: Views are page-level containers, components are reusable pieces
