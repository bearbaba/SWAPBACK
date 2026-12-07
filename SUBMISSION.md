# SWAPBACK — Intelligent Contract Submission Package

> Trạng thái đóng gói 07/12/2026: contract mới `SwapbackExchange` đã deploy Studionet, demo đầy đủ FINALIZED kèm readback, 37/37 test đạt, genvm-lint sạch. Gói này chưa nộp Portal/YouTube/X — chờ cổng tự chấm và agent chính nộp.

## Form fields (GenLayer Builder — Intelligent Contract)

- **Category:** Builder — Intelligent Contract
- **Title:** SWAPBACK — Consensus Exchange Eligibility with Scarce Replacement Inventory Holds
- **Submitter:** bearcrypto2021 (participant #265)
- **GitHub:** https://github.com/bearbaba/SWAPBACK
- **Contract (Studionet):** `0x36785a1cE308DAba8416d59baC5E8BF9C336e427` — https://explorer-studio.genlayer.com/address/0x36785a1cE308DAba8416d59baC5E8BF9C336e427 · Studio import: https://studio.genlayer.com/?import-contract=0x36785a1cE308DAba8416d59baC5E8BF9C336e427

### Description (≤950 ký tự)

SWAPBACK is an original GenLayer Intelligent Contract for product-exchange disputes: a buyer files an evidence brief (advertised spec vs delivered item) and a seller exchange rubric, and validator LLMs independently judge whether the delivered item materially conflicts with the advertised features, grounding each verdict in a verbatim quote and clause. The verdict alone moves nothing — an ELIGIBLE claim may reserve exactly one scarce replacement unit, pinned to the decision digest; the hold expires and releases the unit, and the seller fulfills exactly once. Inventory conservation (available + held + fulfilled = seeded) is asserted on every write. Verified on Studionet: 37/37 tests, genvm-lint clean, live demo with ELIGIBLE and DENIED verdicts, double-reserve, replay-fulfill, wrong-digest, wrong-role and expired-hold attempts all rejected on-chain. Testnet only; not audited.

### How it works

1. **Seed inventory.** Operator gọi `seed_inventory(sku, quantity)`: tồn kho thay thế lên chain với bất biến bảo toàn `available + held + fulfilled = seeded` kiểm tra ở mọi lần ghi.
2. **File the claim.** Buyer (hoặc operator đăng ký thay) gọi `file_claim(claim_id, buyer, seller, sku, snapshot_sha256, brief, rubric)`: brief quảng cáo-vs-thực nhận và rubric đổi hàng được niêm phong cùng hash snapshot.
3. **Adjudicate by consensus.** `adjudicate(claim_id)`: mỗi validator chạy lại LLM độc lập, khớp outcome ELIGIBLE/DENIED và yêu cầu quote ∈ brief, clause ∈ rubric nguyên văn; bất đồng thì không ghi verdict. Verdict sinh `decision_digest` ghim claim + snapshot + outcome + quote + clause.
4. **Reserve one unit.** Buyer gọi `reserve(claim_id, decision_digest, hold_seconds)`: chỉ claim ELIGIBLE, đúng digest, còn hàng mới giữ được đúng 1 đơn vị với deadline; giữ lần hai, sai digest, sai vai, claim DENIED đều bị từ chối on-chain.
5. **Fulfill once or release.** Seller (hoặc operator-kho) `fulfill` đúng một lần trước deadline; quá hạn bị từ chối, `expire_hold` không cần quyền nhả đơn vị về `available` và claim về ELIGIBLE để giữ lại; `cancel` cũng nhả hàng.
6. **Verify final state.** `read_contract` đọc `get_inventory` (conserved: true), `get_claim` từng claim, `get_stats` để xác minh trạng thái cuối.

### Demo evidence — tx set Studionet 07/12/2026 (ví Muse ký, tất cả FINALIZED)

| Bước | Kết quả | Tx hash |
|---|---|---|
| Deploy SwapbackExchange | FINALIZED SUCCESS | `0x991077faf16762b006626697dda6b69a0829cc9018668f6180d59351babb15d7` |
| Seed inventory 2 units | FINALIZED — available 2 | `0x8d5fd28eb98e232b45869915db9dd03e89341c23fe1f83ed777fc1cc3abf5455` |
| File claim A | FINALIZED | `0xb335b9636d121b2bc8e058bfeb7f8a4248a222e02dffac8ce6fbfe402aa29d06` |
| Adjudicate A | ELIGIBLE (5.3/40h quảng cáo vs 5.0/18h thực nhận) | `0x961ba041fd58b82db5fae35030564f4d6be64d0c707714d6f654acb8007966ae` |
| Reserve A sai digest | FINALIZED ERROR — từ chối (kỳ vọng) | `0x74fe0c5094370f2ec161f7c150ac26de139d264eea3dd50ad14245c049c5ab01` |
| Reserve A | FINALIZED — available 1, held 1 | `0xbf1dd6e993412ad1c352c37be41467b6bc792f41192fa40d4a070d7359fbab78` |
| Reserve A lần hai | FINALIZED ERROR — double-reserve bị chặn | `0x48c378785c0a355b46be27ad06d008dd66859dc3a9d7fb1d8a617d4081c30f97` |
| Fulfill A | FINALIZED — held → fulfilled 1 | `0x9058b284f6e5ba74b8377120c3b1c8f15499ccd8ebaab5d40d66c84b5a940f43` |
| Fulfill A replay | FINALIZED ERROR — replay bị chặn | `0x8d82add4fb118555e95469e1d6947cc24a3641ed62a11118bdb0efcd7716cfa0` |
| File claim B | FINALIZED | `0xc63a7ab2587f3e85fc2bd217a353d72452b5c7ccd0f606e4cd06762333246abd` |
| Adjudicate B | DENIED (hàng khớp quảng cáo, chỉ đổi màu) | `0x21ff715d8145163a171d7fd8f39b99a4dff781303cafcfd0abe1432b2001b29f` |
| Reserve B | FINALIZED ERROR — claim DENIED không chạm tồn kho | `0x13d3f424d7d81e2228f8430d9cc25febe5364b0e026c7be0c8a51d739572e61a` |
| File claim C (buyer-of-record khác ví ký) | FINALIZED | `0x39759c17258bbaa5b98d2edfa6f877adc30f1bcae42cdcea54474cad1532fbd7` |
| Adjudicate C | ELIGIBLE | `0xdbfabb1d1d002801a1b5a1e94fbd652ffeefbab08bb34a330385ff15d229bb26` |
| Reserve C sai vai | FINALIZED ERROR — không phải buyer | `0x85dce59f2fbe99334b3e23f6a3dc5e15cea4c5a820df5f7c5f79f696a7424a5a` |
| Cancel C | FINALIZED — CANCELLED | `0x1f8454f73b3676f933f25a7cf9e2b7d30d5864034c40d2bdd3964ec00eee3b0b` |
| File claim D | FINALIZED | `0x2952f0a60cda1dd44d46ef8d7aa4d52fcaf0eefa8cf480562f473bcb4faa5ea2` |
| Adjudicate D | ELIGIBLE (ANC 42dB/USB-C vs 25dB/micro-USB) | `0xcfe273e2df2219ada38ccea3e20af321bdfcd6b160de405dff66b1ca0aa47af9` |
| Reserve D hold 30s | FINALIZED — available 0, held 1 | `0x67467726b43254ad40fd4e800921cb0d1cb18e5f6d240ac3c1421201ac0d0311` |
| Fulfill D sau hết hạn | FINALIZED ERROR — hold expired | `0x53211c439b7dd22054dc9b0ef672437086ee7d489f40598b5b65199b11641907` |
| Expire hold D | FINALIZED — đơn vị về available, claim ELIGIBLE | `0xbeaf2a7a6664f18c8cccb6307ed72b792119ade67bea33cae4001f3eb82f8cbc` |
| Re-reserve D | FINALIZED — RESERVED | `0x26727d48f6722f4f272661f1c5b8030d20f994f003eb06be4e50af427bdf42bf` |
| Cancel D | FINALIZED — nhả hàng, CANCELLED | `0xd3ee038324b7c1f308b3c056e2202f6667543ccd80e7c6d69f8de57778fff604` |

Explorer từng tx: `https://explorer-studio.genlayer.com/tx/<tx hash>`. Transcript đầy đủ: `tests/studionet-demo-transcript.txt`. Trạng thái cuối đọc lại: inventory `{seeded: 2, available: 1, held: 0, fulfilled: 1, conserved: true}`; stats `{claims_filed: 4, holds_expired: 1, units_fulfilled: 1}`; claim A FULFILLED, B DENIED, C/D CANCELLED. Sáu tx negative đã xác minh receipt `FINISHED_WITH_ERROR` + `MAJORITY_AGREE`.

### Testing & security summary

- **37/37 unit test đạt** (`python3 -m unittest discover -s tests -v`, stub GenVM cục bộ): bảo toàn tồn kho, double-reserve, replay fulfill, hết hạn hold, sai digest, sai vai, hết hàng, validator bất đồng không ghi verdict, quote không grounded bị loại, prompt-injection surface.
- `genvm-lint check` sạch: SwapbackExchange 11 methods (4 view, 7 write).
- SECURITY.md ánh xạ 16 mục kiểm tra → cơ chế → tên test.
- Phạm vi trung thực: Studionet/testnet, chưa audit độc lập; demo ký một ví (Muse = operator + buyer; seller-of-record là ví chính của Pham, không ký; operator fulfill thay kho — đường seller tự ký chứng minh bằng unit test); brief là tóm tắt công khai neo bằng SHA-256 snapshot, contract không tự fetch bằng chứng gốc; không vận chuyển hàng thật — hậu quả on-chain là trạng thái giữ/nhả/fulfill mà kho hạ nguồn ghim theo.

### Evidence list cho form (Title + Description + Evidence)

1. GitHub repo: https://github.com/bearbaba/SWAPBACK (contract, tests, transcript, SECURITY.md, SUBMISSION.md).
2. Explorer contract: https://explorer-studio.genlayer.com/address/0x36785a1cE308DAba8416d59baC5E8BF9C336e427
3. Explorer adjudicate ELIGIBLE: https://explorer-studio.genlayer.com/tx/0x961ba041fd58b82db5fae35030564f4d6be64d0c707714d6f654acb8007966ae
4. Explorer fulfill: https://explorer-studio.genlayer.com/tx/0x9058b284f6e5ba74b8377120c3b1c8f15499ccd8ebaab5d40d66c84b5a940f43
5. Explorer denied-reserve ERROR: https://explorer-studio.genlayer.com/tx/0x13d3f424d7d81e2228f8430d9cc25febe5364b0e026c7be0c8a51d739572e61a
6. Video demo (YouTube, agent chính đăng sau cổng): xem STATUS.md.

### Screenshot list (PNG trong `screenshots/`)

1. `01-explorer-deploy.png` — deploy tx FINALIZED.
2. `02-explorer-adjudicate-eligible.png` — adjudicate A FINALIZED, Consensus Accepted.
3. `03-explorer-reserve.png` — reserve A FINALIZED.
4. `04-explorer-fulfill.png` — fulfill A FINALIZED.
5. `05-explorer-double-reserve-error.png` — double-reserve FINALIZED ERROR.
6. `06-explorer-denied-reserve-error.png` — reserve trên claim DENIED bị từ chối.
7. `07-explorer-expire-hold.png` — expire hold D FINALIZED.
8. `08-explorer-contract.png` — trang contract với toàn bộ tx demo.

### X draft (chờ đăng, không tự đăng)

SWAPBACK: exchange disputes are subjective, but replacement stock is not. A GenLayer Intelligent Contract lets validators judge advertised-vs-delivered evidence with verbatim grounding, then binds each ELIGIBLE verdict to exactly one scarce inventory hold — expiring, releasable, fulfillable once. Double-reserve, replay, wrong-digest and expired-hold attempts are rejected on-chain; inventory conservation is asserted on every write. Live on Studionet with a full finalized tx trail. Testnet demo, not audited. Repo: github.com/bearbaba/SWAPBACK #GenLayer #IntelligentContracts

### YouTube package

- **Title:** SWAPBACK — GenLayer Exchange Verdicts Bound to Scarce Replacement Stock
- **Description:** A buyer files advertised-vs-delivered evidence; GenLayer validators judge exchange eligibility with verbatim quote/clause grounding. An ELIGIBLE verdict unlocks exactly one on-chain replacement hold pinned to the decision digest — holds expire and release stock, fulfillment happens exactly once, and inventory conservation is asserted on every write. Live Studionet demo with ELIGIBLE and DENIED verdicts plus six rejected abuse attempts. Testnet demonstration; not audited. Repo: https://github.com/bearbaba/SWAPBACK
- **Tags:** GenLayer, Intelligent Contract, exchange eligibility, inventory hold, validator consensus, Studionet
- **Thumbnail:** `swapback-logo.png` + khung mở đầu video.

## Phân biệt với MODAPPEAL (suất Contract còn lại)

MODAPPEAL phán quyết kháng cáo kiểm duyệt nội dung và di chuyển trạng thái hiển thị bài viết (RESTORE/REVISION/HIDDEN). SWAPBACK phán quyết điều kiện đổi hàng thương mại và di chuyển **tồn kho thay thế khan hiếm**: máy trạng thái reserve → fulfill/expire/cancel với bất biến bảo toàn số lượng, hold có deadline, digest ghim verdict, phân vai buyer/seller/operator-kho. Hai cơ chế hậu quả khác nhau hoàn toàn (trạng thái nội dung vs phân bổ tài nguyên hữu hạn), khác miền bài toán, khác outcome (ELIGIBLE/DENIED vs RESTORE/ALLOW_REVISION/DENY), khác cấu trúc contract (inventory + claims + stats vs case freeze + execute).
