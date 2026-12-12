# Báo cáo Phase 2 — Application & DevSecOps (TV2)

## A. Executive Summary

Đã xác minh baseline backend, build và chạy image local `linux/amd64`, chuẩn bị manifests theo digest và smoke tests. Bằng chứng kiểm thử local trước đây ghi Compose **63/63**, coverage `app` **100%**. Ngày 12/12/2026, chạy lại tests trên working tree tại HEAD `4f8ac10`: **41/41 renderer PASS** và **35/35 DSN preflight PASS**. Người dùng cũng xác nhận đã chạy lại **76/76 tests PASS** trên Windows với `--basetemp` riêng. Baseline IaC đã được người dùng xác minh: `origin/main = f420fc8` chứa Implementation V7 `56bb80f`; Git baseline không còn là blocker. Kết quả kubeconform **5/5 tài nguyên PASS** trước đây chỉ dùng schema `1.29.5`; schema phù hợp với K3s `v1.35.10+k3s1` chưa được kiểm thử đầy đủ. **PASS offline không chứng minh kết nối RDS thực tế.** Gate 1A **NOT READY**, Gate 1B chưa được phê duyệt thực thi; kiểm thử runtime trên Harbor, K3s và RDS vẫn **BLOCKED**. **Gate 2 NOT VERIFIED; Phase 2 chưa đủ điều kiện đóng.**

| Work package | Files changed | Kết quả kiểm thử | Dependency còn thiếu | Trạng thái |
| --- | --- | --- | --- | --- |
| P2-00 | `docs/phase2/00-baseline.md` | SHA và PR đã đối chiếu. Unit `52/52`, Compose `63/63`, coverage `100%`, Alembic head duy nhất. | Tag release chưa thấy, baseline theo SHA vẫn dùng được. | **PASS** |
| P2-07 | `deploy/phase2/README.md` | Build `runtime` local `linux/amd64`, chạy non-root, migrations và CRUD local pass. | Harbor hostname/SAN/CA, project, quyền push và digest từ registry. | **PARTIAL** |
| P2-08 | `deploy/phase2/README.md`, hai template workload | Job và Deployment tham chiếu `harbor-pull` theo namespace. Kiểm tra cấu trúc pass; schema `1.29.5` pass trong lượt trước, chưa kiểm thử schema `1.35.10`. | Kubeconfig hạn quyền, Worker đã trust CA và bằng chứng pull. | **BLOCKED** |
| P2-09 | `deploy/phase2/render.py`, `deploy/phase2/tests/test_render.py`, `deploy/phase2/preflight_dsn.py`, `deploy/phase2/tests/test_preflight_dsn.py`, `deploy/phase2/requirements-test.txt`, `deploy/phase2/README.md`, `deploy/phase2/templates/`, `deploy/phase2/smoke.py`, `deploy/phase2/verify_schema.py`, `docs/phase2/09-app-smoke.md` | Chạy lại **41/41 renderer PASS**, **35/35 DSN preflight PASS**. Kubeconform **5/5 PASS** và Alembic, probes, CRUD, persistence trên PostgreSQL local là bằng chứng lượt trước; schema chưa khớp bản K3s đang ghim. PASS offline không xác minh RDS thực tế. | Schema `1.35.10`, image digest, Worker selector thực, namespace/controller/TLS, RDS và secrets. | **PARTIAL** |
| P2-10 | `docs/phase2/09-app-smoke.md` | Smoke local và kịch bản Gate 2 đã kiểm tra ở phạm vi nêu bên dưới. | Đích triển khai đã được duyệt và bằng chứng từ cluster/registry/RDS thật. | **BLOCKED** |
| P2-11 | `REPORT_PHASE2_TV2.md` | Source preparation và offline tests đã hoàn thành, 76/76 PASS. Git baseline IaC đã được người dùng xác minh: `origin/main = f420fc8` chứa Implementation V7 `56bb80f`. Các bằng chứng build/Compose/runtime local trước đây được giữ riêng. Chưa đủ điều kiện đóng Phase 2. | AWS Gate 1A remediation, phê duyệt Gate 1B và S3 bootstrap, cập nhật RDS version sau khi xác minh offering, schema/runtime validation, registry digest, runtime logs và nghiệm thu chung với TV1. | **PARTIAL** |

## B. Git Baseline

- Đối chiếu Git local ngày 12/12/2026: repository `CaoSangg/python-app-backend`, checkout `feature/phase2-app-preparation`, HEAD `4f8ac108ddc60c4ea3de81bc1e4b3ff4da11b9a4`. Nhánh đã tracking `origin/feature/phase2-app-preparation`; `git branch -vv` không báo ahead/behind so với remote-tracking ref hiện có.
- Local `main` và `origin/main` cùng SHA `91df667ec1ad8e877b5a1cab51f1025a3891e515`. Đây là baseline build/test local trước đây, khác HEAD nhánh preparation hiện tại. Lần đối chiếu này không fetch hoặc kiểm tra lại refs trên GitHub.
- Riêng repository IaC `tanquoc18/aws-terraform-iac`, người dùng đã xác minh `origin/main = f420fc8` là merge commit trên `main`, chứa commit Implementation V7 `56bb80f`. Lệnh `git merge-base --is-ancestor 56bb80f origin/main` trả exit code `0`; PR #2 và PR #3 đã merge vào `main`. Đây là bằng chứng do người dùng cung cấp; Git baseline IaC không còn là blocker.
- Working tree đã có thay đổi trước lần cập nhật báo cáo này: `REPORT_PHASE2_TV2.md`, `deploy/phase2/README.md`, `deploy/phase2/preflight_dsn.py`, `deploy/phase2/requirements-test.txt`, `deploy/phase2/tests/test_preflight_dsn.py` và `deploy/phase2/tests/test_render.py`. Kết quả 76 tests bên dưới áp dụng cho working tree này, không chỉ commit HEAD.
- Bằng chứng lịch sử: Phase 1 Release Hardening merge tại `901fe18377ec6b275344cfb6b9499ea99058913f`, đã xác nhận qua GitHub API và Git ancestry trong lượt trước. Tag `v1.0.0-phase1` chưa thấy ở local và remote trong lượt đó; chưa kiểm tra lại lần này. Image local gắn tag bằng SHA đầy đủ của baseline build. [Release Hardening PR #3](https://github.com/CaoSangg/python-app-backend/pull/3) · [P2-00 baseline](docs/phase2/00-baseline.md)

## C. Backend Verification

Các kết quả trong mục C và D là bằng chứng từ lượt xác minh local trước đây, không chạy lại ngày 12/12/2026. Kết quả tests vừa chạy được ghi riêng tại mục E.

| Lệnh hoặc phép kiểm tra | Bằng chứng local trước đây |
| --- | --- |
| `python -m pip check` và unit/guard Pytest trên host | Python 3.12.10, `52 passed in 3.96s`, coverage `100%` gồm nhánh. |
| `docker compose --profile test run --rm --build -T test` | Project riêng có `db_test` trên mạng nội bộ, không nhận `DATABASE_URL` ở runner. Python 3.12.16, `63 passed in 4.30s`, coverage `100%` gồm 126 câu lệnh và 10 nhánh. |
| `python -m alembic heads`, `python -m alembic upgrade head --sql` | `750af730f01c (head)` và SQL PostgreSQL hợp lệ khi sinh offline. |
| Compose `up --no-build --wait`, SQL và `alembic check` | PostgreSQL 16.16 mới trên `tmpfs`. Migration service `exited 0`, `alembic_version=750af730f01c`, `public.song` tồn tại. Alembic báo `No new upgrade operations detected`. |
| `smoke.py health`, `crud`, `seed`, `check` | Probe `200/200`. CRUD `201/200/204` và GET sau xóa `404`. Sentinel còn nguyên sau khi container web đổi ID, sau đó dọn thành công. Chạy trực tiếp qua HTTP loopback tới runtime image trong Compose. |
| Dừng `db` tạm và kiểm tra `verify_schema.py` | Liveness vẫn `200`, readiness `503` với body `{"detail":"Database unavailable"}`. Read-only checker từ chối kết nối local không TLS, exit `1` như dự kiến. Phép thử dương với RDS TLS chưa chạy. |

Test ở đây dùng PostgreSQL tạm và `.env.example`. Named-volume persistence ở Phase 1 là bằng chứng lịch sử. Trong lượt xác minh local trước đây, persistence được kiểm tra bằng cách tái tạo web container trong khi giữ DB tạm đã migrate. App code, dependencies, Dockerfile, Compose và migration history được dùng nguyên từ baseline.

## D. Container & Harbor Readiness

| Mục | Kết quả |
| --- | --- |
| Lệnh build | `docker build --platform linux/amd64 --target runtime --label org.opencontainers.image.revision=<source-sha> -t song-management:<source-sha> project` |
| Platform | `linux/amd64`, phù hợp với AMI Ubuntu amd64 và Worker `t3.large` khai báo trong `terraform/modules/ec2-k3s/` và tài liệu `04-resources.md` của TV1. Kiến trúc Worker đang chạy chưa xác minh. |
| Tag local | `song-management:91df667ec1ad8e877b5a1cab51f1025a3891e515` |
| Local image ID | `sha256:9ba95e55d5a3968106eeace54729b1a0dee6e0da194759c97d24b2b1da65e3fd` |
| Base image đã resolve | `python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b` từ log build. |
| Runtime | `.Config.Cmd` gọi `uvicorn app.main:app` cổng `8000`. Xác minh trong container UID/GID `10001:10001`, Python `3.12.16`, root filesystem chỉ đọc. App directory có `app`, `migrations`, `alembic.ini`. Kiểm tra không thấy test packages và các đường dẫn `.env`, `.aws`, `.docker`, `.kube`. |
| Harbor | **BLOCKED**. Chưa có registry digest được xác minh. Quy trình push/pull theo SHA và thu digest nằm trong [runbook workload](deploy/phase2/README.md). |

## E. Kubernetes Manifests

`deploy/phase2/` là vị trí tạm cho tới khi nhóm chốt repo manifest. `render.py` tạo các giai đoạn `00-namespace.yaml`, `10-migration.yaml` và `20-workload.yaml`. Giai đoạn API gồm Deployment một replica, ClusterIP và Ingress HTTPS. Release ID, digest, Worker selector, ingress class, hostname và TLS Secret nhận từ input. Render từ chối image chỉ có tag hoặc ghi đè thư mục đã tồn tại.

Job và API dùng cùng image digest và Worker selector. Job chạy `alembic upgrade head`; runbook dùng `create` với ID mới rồi dừng trước rollout nếu `kubectl wait` không thấy `Complete`. Cả hai dùng `harbor-pull`, runtime DB secrets theo role, ConfigMap `rds-ca` và verify-full. Bản render chứa tham chiếu cấu hình/secret, không chứa payload secret. Pods dùng UID/GID 10001, root filesystem chỉ đọc, seccomp `RuntimeDefault`, drop capabilities và tắt mount service account token.

Renderer đã sửa validation để chấp nhận Harbor FQDN có hoặc không có port, giới hạn port trong `1–65535` và yêu cầu Worker label value khác rỗng. Kubernetes qualified label keys vẫn được hỗ trợ. Chạy lại ngày 12/12/2026 với Python `3.12.10`, Pytest `8.4.2`, PyYAML `6.0.3` trên working tree tại HEAD `4f8ac10`:

```powershell
& '..\.venv-phase1\Scripts\python.exe' -B -m pytest deploy/phase2/tests/test_render.py deploy/phase2/tests/test_preflight_dsn.py -p no:cacheprovider --basetemp 'D:\Project_DevOps\.venv-phase1\report-refresh-tests-20261212'
```

Kết quả **76 passed in 9.59s**, gồm **41/41 renderer PASS** và **35/35 DSN preflight PASS**. Bộ renderer bao phủ digest, port, Worker label, release ID, hostname và hai test case cho TLS contract của Job/Deployment. Hai case bổ sung kiểm tra YAML thực sự render: environment, DB Secret reference, ConfigMap key, CA mount chỉ đọc và đường dẫn CA. Bộ DSN preflight kiểm tra URL, từ chối TLS query overrides, yêu cầu `PGSSLMODE=verify-full` cùng `PGSSLROOTCERT=/etc/rds-ca/ca-bundle.pem`, và kiểm tra không lộ URL/password trong output. Lần chạy này không đo lại coverage ứng dụng.

**Giới hạn DSN preflight:** Đây là kiểm tra cấu hình offline, không kết nối mạng, không đọc file CA và không xác minh Secret đang triển khai. **35/35 PASS không chứng minh CA hợp lệ, xác minh TLS thành công hoặc kết nối RDS thực tế.** Các bằng chứng đó vẫn chờ handover và kiểm thử runtime.

**Giới hạn schema:** Lượt offline trước dùng Python 3.12, PyYAML 6.0.3 và `kubeconform v0.8.0 -strict -summary -kubernetes-version 1.29.5` từ schema cache local, đạt **5/5 PASS** (5 valid, 0 invalid, 0 errors, 0 skipped). Lượt đó còn kiểm tra namespace, selectors, ports, TLS, secret refs, cùng digest, probes và security context bằng Python assertions; fixture dùng hostname `.invalid` và digest giả, nằm ngoài repo. Kết quả này chỉ áp dụng cho schema `1.29.5`, không chứng minh tương thích với bản K3s đang ghim.

IaC local hiện ghim **K3s `v1.35.10+k3s1`** trong `ansible/inventory/hosts.ini.tpl` và các role K3s; tài liệu TV1 `docs/phase2/08-k3s.md` cùng ghi phiên bản này. Schema Kubernetes `1.35.10` chưa được kiểm thử trong lần cập nhật này: **NOT VERIFIED**. Cần render và chạy lại kubeconform với schema phù hợp, ghi kết quả thực tế; nếu schema không có sẵn, giữ giới hạn này trong báo cáo. Sau khi có quyền truy cập, xác nhận server version, dùng kubectl tương thích và kiểm tra admission trên cluster thật. Bằng chứng client `kubectl v1.34.1` của lượt trước không xác minh phiên bản server.

## F. Application Acceptance

- **Git baseline IaC đã xác minh:** Repository `tanquoc18/aws-terraform-iac`, `origin/main = f420fc8` là merge commit trên `main`; `56bb80f` là commit Implementation V7 đã được chứa trong baseline này. Người dùng kiểm tra trực tiếp bằng `git merge-base --is-ancestor 56bb80f origin/main`, exit code `0`, và xác nhận PR #2, PR #3 đã merge vào `main`. Git baseline IaC không còn là blocker; lần đồng bộ này ghi nhận bằng chứng người dùng cung cấp, không chạy lại thao tác remote.
- **Gate 1A: NOT READY.** Còn AWS remediation, S3 remote state bootstrap chưa được phê duyệt và RDS version cần cập nhật sau khi xác minh offering. **Gate 1B: chưa được phê duyệt thực thi.** Việc merge source không cấp quyền bootstrap hoặc triển khai AWS.
- **Gate 2: NOT VERIFIED.** Harbor, K3s và RDS thực tế chưa có bằng chứng nghiệm thu. Schema Kubernetes `1.35.10` chưa được kiểm thử đầy đủ; Kubernetes runtime/admission chưa được xác minh. A08–A13 giữ nguyên trạng thái **BLOCKED / NOT VERIFIED** theo từng tiêu chí dưới đây.

Chưa có bằng chứng độc lập về hạ tầng, registry digest, TLS hoặc kết nối RDS của workload này. PASS từ renderer, DSN preflight và kubeconform offline không thay thế nghiệm thu runtime. Dùng quy trình verify TLS trong runbook TV2 khi có đủ handover.

| Tiêu chí `PHASE2.md` | Kỳ vọng | Thực tế và bằng chứng TV2 | Trạng thái runtime |
| --- | --- | --- | --- |
| A08 | Harbor HTTPS/SAN/CA, push/pull | Image local sẵn sàng. Chưa có endpoint, CA, xác minh registry hoặc push/pull. | **BLOCKED** |
| A09 (TV1) | Hai node Ready, Worker không nhận inbound Internet | Có thiết kế và báo cáo TV1. Chưa có kubeconfig hoặc network evidence được bàn giao để TV2 đối chiếu. | **NOT VERIFIED** |
| A10 | Worker kéo đúng digest từ Harbor qua TLS | Offline kiểm tra `imagePullSecrets` và digest pin. Chưa có pull events hoặc node runtime. | **BLOCKED** |
| A11 | Migration Job trên Worker, RDS đúng schema | Compose migration trên PostgreSQL mới pass trong lượt trước. Job template và read-only checker sẵn sàng; DSN preflight 35/35 PASS chỉ kiểm tra cấu hình offline. Chưa có bằng chứng Job/RDS thật hoặc kết nối TLS thành công. | **BLOCKED** |
| A12 | Qua Ingress, hai probes và CRUD hoạt động | Pass trên Docker loopback. Chưa kiểm tra Service/EndpointSlice/Ingress runtime. | **BLOCKED** |
| A13 | Dữ liệu giữ nguyên qua tái tạo Pod | Sentinel qua tái tạo web container local pass. Chưa có Pod UID và bằng chứng từ RDS. | **BLOCKED** |

## G. Handover cần TV1

1. Kết quả AWS Gate 1A remediation, phê duyệt S3 remote state bootstrap và Gate 1B trước khi thực thi. Bàn giao RDS version đã cập nhật sau khi xác minh offering. Trạng thái AWS/cluster phải có evidence đã che dữ liệu nhạy cảm: RDS available, private, hai node Ready, kiến trúc Worker và bằng chứng SG chỉ cho Worker tới RDS TCP 5432.
2. Harbor HTTPS hostname/port và SAN, CA dùng cho client và containerd, project/repository, quyền push/pull và xác nhận Worker trust. Sau khi được duyệt push, TV2 thu tag/digest thật.
3. Kubeconfig/context hạn quyền, namespace, label/taint thực của Worker, ingress class/hostname, TLS Secret và phạm vi public entrypoint đã duyệt.
4. RDS hostname thật, port, tên DB, CA region và quyền cho role migrator/app. Chốt cách cấp DSN runtime, không trao đổi plaintext qua Git/log.

## H. Remaining Issues

Git baseline IaC đã xác minh; không còn dependency về Git ancestry hoặc trạng thái merge PR #2, PR #3. Source preparation và offline tests đã hoàn thành, nhưng **P2-11 vẫn PARTIAL; Phase 2 chưa đủ điều kiện đóng**. Các dependency còn lại:

1. AWS Gate 1A remediation: **NOT READY**. S3 remote state bootstrap chưa được phê duyệt; Gate 1B chưa được phê duyệt thực thi.
2. RDS version cần cập nhật sau khi TV1 xác minh offering phù hợp.
3. Harbor/K3s/RDS runtime handover: endpoint, CA/TLS, quyền truy cập, Worker labels và runtime secrets; chưa có registry digest hoặc runtime logs để nghiệm thu.
4. Kubernetes schema `1.35.10` và runtime/admission validation phù hợp với server thực tế; kết quả schema `1.29.5` trước đây không đủ để xác nhận tương thích.
5. Gate 2 acceptance evidence và nghiệm thu chung với TV1: **NOT VERIFIED**, các tiêu chí A08–A13 vẫn **BLOCKED / NOT VERIFIED**.

Review manifests và vị trí repo trước. Khi đã có handover và được phép, xác minh TLS/pull, thu registry digest, render lại với giá trị thật, rồi chạy Migration Job trước workload. Nghiệm thu A11–A13 theo [kịch bản smoke](docs/phase2/09-app-smoke.md) và đối chiếu A08–A10 với TV1. Gate 2 cần bằng chứng runtime và xác nhận chung, gồm kết nối RDS xác minh TLS thành công. **Offline tests PASS không chứng minh kết nối RDS thực tế.** Tooling, Git và test trong lần này không xác lập quyền triển khai AWS, Harbor hoặc K3s thật.
