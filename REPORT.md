# DescBudget v3 measuring-paper redesign

The English and Arabic pages use a light paper background, raised paper panels, hairline rules, ink text and ultramarine actions. Highlighter yellow marks the cutoff, selection, focus and ruler scan. The cut marker and focus indicator have ink outlines so their edges are visible against paper. The page background is solid, and the repeating ruler tick strip sits directly below the hero. The segmented gauges show the fitted and overflow portions in both reading directions.

The instrument-panel layout, page copy and Budget bench script are preserved. The bench counts Unicode code points and cuts the fictional description at the lower of the requested cut limit and the context-window size. The example is visible with JavaScript disabled. The reduced-motion rule disables the scan and fill animations.

The logo, 16 by 16 favicon and 1200 by 630 social card use the measuring-paper palette and segmented bar. All rendered assets and fonts are local or system-provided.

## Verified

- Checked the English and Arabic source for one hero meter, hero actions, the content wrapper, one closing head and body tag, the native footer as the last body element, and all ten community options. Preserved the escaped owner and host placeholders and supplied the literal QidarSarhan in the body metadata for the launch finalizer.
- Parsed each SVG and the page metadata. Checked the favicon and social-card dimensions and scanned both pages, the SVGs and the tokens for legacy colors.
- Ran both inline bench scripts in Node with simulated DOM elements. Checked initial rendering, Unicode input, a shorter description, a context-limited cutoff, a zero limit, invalid input and recovery, and an empty description.
- Calculated WCAG contrast using relative luminance from linearized sRGB. Ink on paper measures 16.09:1, muted text on paper 6.80:1, muted text on raised paper 7.35:1, ultramarine on paper 7.37:1, white on ultramarine 8.46:1, and green on raised paper 4.89:1. Ink against highlighter yellow measures 12.89:1.

## Unverified

- Headless Chrome and Edge exited with GPU-process errors. Browser rendering, favicon legibility at 16px, live keyboard and assistive-technology behavior, and browser reduced-motion behavior remain unverified.
- Live client installation, listing text, token conversion, allocation, tie-breaking, collision precedence, and routing effects remain unverified.
- The v4 build and launch finalizer were not run. No Python or Git commands were used.
