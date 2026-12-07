# SWAPBACK — Trạng thái đóng gói (07/12/2026)

## Đã xác minh

- **Contract:** `SwapbackExchange` deploy Studionet `0x36785a1cE308DAba8416d59baC5E8BF9C336e427`, deploy tx `0x991077faf16762b006626697dda6b69a0829cc9018668f6180d59351babb15d7` FINALIZED. Protocol `swapback-exchange-v1`, 11 methods (4 view, 7 write).
- **Cơ chế mới (phân biệt MODAPPEAL):** máy trạng thái giữ hàng tồn kho on-chain — `seed_inventory` → `file_claim` → `adjudicate` (consensus ELIGIBLE/DENIED, quote/clause nguyên văn, decision digest) → `reserve` đúng 1 đơn vị ghim digest → `fulfill` đúng một lần / `expire_hold` nhả hàng / `cancel` nhả hàng. Bất biến `available + held + fulfilled = seeded` kiểm tra ở mọi lần ghi. Phân vai operator/buyer/seller; buyer không tự fulfill được.
- **Tests:** 37/37 đạt cục bộ (`python3 -m unittest discover -s tests -v`), `genvm-lint check` sạch. CI GitHub xanh: run `47805525218` trên commit `200e4b7862cdcd6db6abd90d5308955991cc84f3`.
- **Demo live:** 4 claim, verdict ELIGIBLE×3 + DENIED×1 (đều lần adjudicate đầu, không MAJORITY_DISAGREE), fulfill thành công 1, hết hạn hold nhả hàng + re-reserve thành công. 6 tx negative FINALIZED `FINISHED_WITH_ERROR` (sai digest, double-reserve, replay fulfill, reserve claim DENIED, sai vai, fulfill sau hết hạn) — receipt đã xác minh riêng. Trạng thái cuối: inventory `{seeded: 2, available: 1, held: 0, fulfilled: 1, conserved: true}`, stats `{claims_filed: 4, holds_expired: 1, units_fulfilled: 1}`.
- **Evidence:** transcript `tests/studionet-demo-transcript.txt`; 8 ảnh explorer thật (`screenshots/01–08`, đã kiểm tra trực quan FINALIZED + hash); logo `swapback-logo.png`; video `video/swapback-demo.mp4` 113,9 giây (Muse TTS tự nhiên, phụ đề đốt, ảnh explorer thật + hash đầy đủ trên khung hình, đã kiểm tra khung hình mẫu).
- **Form:** Title + Description 887/950 ký tự + Evidence 6 mục trong `SUBMISSION.md`; SECURITY.md 16 mục ánh xạ test.
- **GitHub:** đã push qua gh API git-data, commit `200e4b78` — https://github.com/bearbaba/SWAPBACK/commit/200e4b7862cdcd6db6abd90d5308955991cc84f3. Quét secret sạch trước khi push. (Clone gốc bị hệ thống gắn cờ rủi ro thực thi nên không chạy code trong clone; contract/test viết mới trong staging, chỉ đọc văn bản clone.)

## Tự chấm (rubric: contract 2 · test+security 2 · demo tx 2 · evidence 1,5 · form 1,5 · novelty 1)

| Hạng mục | Điểm | Căn cứ / trừ điểm |
|---|---|---|
| Contract | 2,0/2 | Cơ chế inventory-hold đầy đủ: bảo toàn suy ra, digest ghim verdict, deadline + nhả hàng, phân vai 3 phía, lint sạch |
| Test + security | 2,0/2 | 37 test phủ mọi đường negative, SECURITY.md 16 mục, CI xanh |
| Demo tx | 1,9/2 | Vòng đời đầy đủ + 6 negative live + readback; trừ 0,1: demo ký một ví (seller-of-record không ký live; đường seller ký chứng minh bằng test) |
| Evidence | 1,5/1,5 | 8 ảnh explorer, transcript hash đầy đủ, video 114s chuẩn kênh |
| Form | 1,45/1,5 | Description 887 ký tự, evidence 6 mục; trừ 0,05: link YouTube chờ agent chính đăng rồi điền |
| Novelty | 0,95/1 | Cơ chế phân bổ tồn kho khan hiếm khác hẳn MODAPPEAL (trạng thái nội dung) và toàn bộ portfolio; trừ 0,05: họ bài toán buyer-claim gần ClaimCheck/COVERDICT, đã giảm thiểu bằng cơ chế stock |
| **Tổng** | **9,8/10** | Đạt cổng 9,8 |

## Còn thiếu / chờ agent chính

1. Đăng video lên YouTube kênh Mạnh huy, điền link vào evidence #6 của SUBMISSION.md.
2. Nộp Portal Builder — Intelligent Contract (Title + Description + Evidence), kiểm tra trùng lặp lại trước khi nộp (Portal 0 kết quả cho SWAPBACK lúc 17:18 07/12/2026).
3. Bài X giới thiệu: bản nháp trong SUBMISSION.md, Pham tự đăng (quy tắc cứng X chính).
4. Giới hạn đã khai: brief là tóm tắt công khai neo SHA-256 snapshot (contract không tự fetch bằng chứng gốc); operator là vai tin cậy (seed/adjudicate/fulfill-kho); chưa audit độc lập; testnet only.
