# SWAPBACK — End-to-end evidence (Studionet)

Contract: `0x36785a1cE308DAba8416d59baC5E8BF9C336e427` — https://explorer-studio.genlayer.com/address/0x36785a1cE308DAba8416d59baC5E8BF9C336e427

Every transaction below is FINALIZED on GenLayer Studionet. Explorer link pattern: `https://explorer-studio.genlayer.com/tx/<tx hash>`. Raw run transcript: `tests/studionet-demo-transcript.txt`. Final state read back from contract: inventory `{seeded: 2, available: 1, held: 0, fulfilled: 1, conserved: true}`; stats `{claims_filed: 4, holds_expired: 1, units_fulfilled: 1}`; claim A FULFILLED, B DENIED, C/D CANCELLED. Six negative transactions verified with receipt `FINISHED_WITH_ERROR` + `MAJORITY_AGREE`.

## Transaction set (07/12/2026, all FINALIZED)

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

## Verification

- 37/37 unit tests pass (`python3 -m unittest discover -s tests -v`).
- `genvm-lint check` clean: SwapbackExchange, 11 methods (4 view, 7 write).
- Studionet/testnet only; not audited.
