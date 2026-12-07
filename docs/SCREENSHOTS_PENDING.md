# Application Screenshot Capture

The frontend HTML and JavaScript were syntax-checked, the static server returned HTTP 200, and all 14 dashboard sections are present. A genuine browser screenshot could not be captured in the build sandbox: its headless Chromium process exited before rendering (GPU process unavailable), and navigation through the browser automation interface was blocked by the sandbox's local/file URL policy.

No synthetic or fabricated application screenshots are included.

After starting the application on the Mac:

```bash
./run_project.sh
```

Open `http://127.0.0.1:5500` in Chrome. Capture these genuine application screenshots with macOS Screenshot (`Shift-Command-4` or `Shift-Command-5`):

1. Executive Overview with historical KPIs and charts.
2. Incident Registration form including road-context fields.
3. Incident assessment showing severity probabilities, cluster and priority components.
4. Clustering comparison and historical profiles.
5. Geographic hotspot map.
6. DOT resource inventory.
7. Recommendation review and allocation history.
8. Intervention and incident status history.
9. Model evaluation and confusion matrix.
10. Reports and exports.

Place the captured images in this folder and update the academic report/presentation if required.
