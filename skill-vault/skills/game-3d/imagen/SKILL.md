---
name: imagen
description: "Generate and manipulate images using available tools and APIs. Use when the user wants to create images, diagrams, or visual content programmatically."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# Image Generation & Manipulation

## Purpose
Create images, diagrams, and visual content using code-based approaches.

## Methods

### SVG Generation
Best for: diagrams, icons, logos, technical illustrations
```html
<svg viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg">
  <!-- shapes, paths, text -->
</svg>
```

### HTML/CSS Art
Best for: dashboards, infographics, styled content
- CSS Grid/Flexbox for layouts
- CSS gradients for backgrounds
- CSS shapes and animations

### Canvas API
Best for: pixel-level control, generative art
```javascript
const canvas = document.createElement('canvas');
const ctx = canvas.getContext('2d');
```

### Mermaid Diagrams
Best for: flowcharts, sequence diagrams, ER diagrams
```mermaid
graph TD
  A[Start] --> B{Decision}
  B -->|Yes| C[Action]
  B -->|No| D[Other]
```

## Guidelines
- SVG for anything that should scale (logos, diagrams)
- Canvas for raster/generative content
- Mermaid for quick technical diagrams
- Always include alt text for accessibility
