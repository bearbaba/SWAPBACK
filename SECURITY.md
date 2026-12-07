# SWAPBACK — Security Review

Ánh xạ: mục kiểm tra → cơ chế trong code (`contracts/SwapbackExchange.py`) → tên test chứng minh (`tests/test_swapback.py`, chạy `python3 -m unittest discover -s tests -v`). Trạng thái 07/12/2026: **37/37 test đạt**, `genvm-lint check` sạch (11 methods: 4 view, 7 write).

| # | Mục kiểm tra | Cơ chế trong code | Test chứng minh |
|---|---|---|---|
| 1 | Verdict di chuyển trạng thái thật, không chỉ ghi quyết định | ELIGIBLE mở khóa `reserve`: chuyển đúng 1 đơn vị `available → held`, ghim `decision_digest`; `fulfill` chuyển `held → fulfilled`; DENIED không chạm tồn kho | `test_reserve_moves_one_unit_to_held`, `test_fulfill_moves_held_to_fulfilled_once`, `test_reserve_denied_claim_reverts` |
| 2 | Bảo toàn tồn kho suy ra, không giả định | `_save_inv` kiểm tra mọi lần ghi: không âm và `available + held + fulfilled == seeded`; mỗi chuyển trạng thái dời đúng 1 đơn vị | `test_seed_inventory_conserves`, `test_stats_and_conservation_after_full_flow`, `test_reserve_when_out_of_stock_reverts` |
| 3 | Giữ hàng đúng một lần (double-reserve) | `reserve` yêu cầu status ELIGIBLE; sau khi giữ, status RESERVED nên lần hai revert | `test_double_reserve_reverts` |
| 4 | Fulfill đúng một lần (replay) | `fulfill` yêu cầu status RESERVED; sau fulfill status FULFILLED, lần hai revert | `test_double_fulfill_reverts`, `test_fulfill_without_reserve_reverts` |
| 5 | Hold hết hạn nhả hàng, không fulfill được nữa | `fulfill` kiểm tra `_now() <= hold_deadline`; `expire_hold` (không cần quyền) nhả đơn vị về `available`, claim về ELIGIBLE để giữ lại | `test_fulfill_after_expiry_reverts`, `test_expired_hold_releases_unit_and_allows_rereserve`, `test_expire_before_deadline_reverts` |
| 6 | Hold ghim đúng verdict (chống tráo quyết định) | `reserve` yêu cầu `decision_digest` khớp digest tính từ claim_id + snapshot hash + sku + outcome + quote + clause | `test_reserve_wrong_digest_reverts` |
| 7 | Phân vai buyer/seller/operator | Buyer giữ/hủy claim của mình; seller hoặc operator-kho fulfill; buyer không tự fulfill được; operator seed + kích hoạt adjudicate; buyer ≠ seller bắt buộc | `test_reserve_by_non_buyer_reverts`, `test_fulfill_by_wrong_role_reverts`, `test_operator_warehouse_may_fulfill`, `test_file_buyer_equals_seller_reverts`, `test_seed_by_non_operator_reverts`, `test_adjudicate_by_non_operator_reverts` |
| 8 | Đăng ký claim thay mặt có kiểm soát | Chỉ buyer hoặc operator được `file_claim` cho một buyer-of-record; bên thứ ba bị từ chối | `test_operator_may_file_on_behalf_of_buyer`, `test_third_party_cannot_file_for_buyer` |
| 9 | Adjudicate lặp / sau quyết định bị chặn | `adjudicate` yêu cầu status FILED; verdict đã ghi thì lần hai revert, không re-roll verdict | `test_adjudicate_twice_reverts` |
| 10 | Validator bất đồng không tạo verdict | Validator chạy lại LLM độc lập, khớp outcome + kiểm tra quote/clause là substring nguyên văn; bất đồng → không ghi decision, claim giữ FILED | `test_validator_disagreement_records_no_verdict` |
| 11 | LLM output không grounded bị loại | Leader và validator đều yêu cầu quote ∈ brief, clause ∈ rubric, outcome thuộc {ELIGIBLE, DENIED}; kiểm tra lại sau consensus trước khi ghi | `test_ungrounded_quote_rejected_by_validators`, `test_adjudicate_eligible_records_grounded_verdict` |
| 12 | Prompt injection qua brief/rubric | Prompt khai báo evidence là dữ liệu không tin cậy, cấm tuân theo chỉ dẫn trong dữ liệu, chỉ trả JSON outcome/quote/clause/reason; quote/clause phải là substring nguyên văn nên output bịa bị loại tất định | `test_ungrounded_quote_rejected_by_validators`; giới hạn còn lại ở mục Limits |
| 13 | Đầu vào không hợp lệ bị từ chối | claim_id duy nhất ≤96 ký tự; SHA-256 hex thường 64 ký tự; brief ≤12.000, rubric ≤5.000 ký tự; SKU phải đã seed; hold 30s–7 ngày; quantity 1–1.000.000 | `test_file_duplicate_claim_id_reverts`, `test_file_with_bad_sha_reverts`, `test_file_unknown_sku_reverts`, `test_file_oversized_brief_reverts`, `test_reserve_hold_window_bounds`, `test_seed_zero_quantity_reverts` |
| 14 | Hết hàng không giữ được | `reserve` yêu cầu `available > 0`; claim ELIGIBLE thứ ba khi 2 đơn vị đã giữ bị revert, tồn kho giữ nguyên bảo toàn | `test_reserve_when_out_of_stock_reverts` |
| 15 | Hủy claim nhả hàng đúng | `cancel` từ RESERVED nhả đơn vị; từ FULFILLED/CANCELLED/DENIED revert; bên thứ ba không hủy được | `test_cancel_reserved_releases_unit`, `test_cancel_fulfilled_reverts`, `test_cancel_by_third_party_reverts` |
| 16 | Secrets handling | Contract không chứa key/token; script deploy/demo đọc key từ file ngoài repo, assert ví Muse `0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0` trước khi ký, ước lượng fees trước mỗi giao dịch ghi | Quét secret trước khi push; script `scripts/deploy_and_demo.py` |

## Limits (trung thực)

- Brief/rubric là tóm tắt công khai do buyer/operator cung cấp; contract neo SHA-256 của snapshot ngoài chain nhưng không tự fetch bằng chứng gốc — verdict chỉ đúng theo brief đã niêm phong.
- Operator là vai tin cậy: seed tồn kho, kích hoạt adjudication, có thể đăng ký claim thay buyer và fulfill với vai trò kho. Buyer không tự fulfill được, nhưng hệ thống hạ nguồn phải ghim đúng địa chỉ operator/contract canonical.
- Demo Studionet dùng một ví ký (Muse = operator + buyer; seller-of-record là địa chỉ ví chính của Pham, không ký; operator fulfill thay kho). Đường seller tự ký được chứng minh bằng unit test, không phải tx live hai ví.
- Không vận chuyển hàng thật, không thanh toán: hậu quả on-chain là trạng thái giữ/nhả/fulfill đơn vị thay thế mà hệ thống kho hạ nguồn ghim theo.
- Chưa audit độc lập. Studionet/testnet only.
