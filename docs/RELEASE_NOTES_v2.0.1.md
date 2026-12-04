# Release Notes — v2.0.1

## 日本語 (ja)

### UI の修正・改善
- **進捗バーの完了表示を修正**: 単一 URL タスクおよび 1 件グループで進捗率 (`current / total`) を進捗バーへ反映し、タスク完了時に明示的に 100% へ更新するよう修正しました。
- **ETA 表示の閉じ括弧崩れを修正**: 進捗行解析時の末尾空白を除去し、`(ETA: 00:00:00)` が正しく表示されるようにしました。
- **900px 幅でのレイアウトはみ出しを修正**: タブバーのスクロール対応 (`setUsesScrollButtons(True)`)、Native エンジン注意ラベルの折り返し配置、設定タブ 2 列フォームの均等幅配分により、ウィンドウ幅 900px でも右端が切れずに収まるよう調整しました。

---

## English (en)

### UI Fixes & Improvements
- **Fixed progress bar remaining at 0% on completion**: Updated task progress handling to reflect `current / total` progress during downloads and explicitly mark non-grouped tasks as finished (`100%`) on completion.
- **Fixed ETA closing parenthesis spacing**: Trimmed trailing whitespace when parsing ETA text so `(ETA: 00:00:00)` renders cleanly.
- **Fixed horizontal overflow at 900px window width**: Enabled tab bar scroll buttons, wrapped the Native engine notice banner onto its own row, and balanced two-column option rows so tabs and controls fit cleanly inside a 900px wide window.
