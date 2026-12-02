# DualCore Visual Dashboard

A cleaner one-screen visual interface for `BahaaRawass/dualcore-sim`.

## Main improvements
- Single-screen dashboard layout designed for presentations
- No page scrolling in normal desktop presentation view
- Scenario selection is a dropdown list instead of many buttons
- Side-by-side core panels with a centered clock and memory area
- Uses your existing simulator engine and real scenario outputs

## Run
From the repository root:

```bash
uv run python visual_demo/server.py
```

Then open:

http://127.0.0.1:8765/

## Notes
- Keep the terminal open in the background while the browser dashboard is running.
- The interface is local only; pushing to GitHub stores the files, but GitHub itself will not run the Python server.
- If your screen is small, the layout may stack vertically. On a normal laptop or projector it should fit as one dashboard.
