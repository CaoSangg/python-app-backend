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

## I. Batch TV2-1 v2 Update (2026-12-13)

- **Thời gian kiểm tra:** `2026-12-13T06:33+07:00` (LOCAL ONLY, working tree sạch trước khi cập nhật báo cáo).
- **Git & Build Input Diff:** `PASS` — `HEAD` = `72b0ffd1b33cc1b074ece3cc8fa4210ad7cb44ad`; `git diff --stat 91df667ec1ad8e877b5a1cab51f1025a3891e515..HEAD -- project/ docker-compose.yml` rỗng.
- **Phase 1 Regression:** `SKIPPED` (inputs unchanged since `91df667ec1ad8e877b5a1cab51f1025a3891e515`), tái sử dụng bằng chứng cũ (`52/52` unit, `63/63` Compose, coverage `100%`).
- **CA Verification:** `PASS` — cả 2 file khớp SHA-256 và không chứa `PRIVATE KEY`:
  - `D:\Project_DevOps\certificates\GATE2_HARBOR_CA.crt` (`d9d09bd7d90453eb01c6517fa076d6a0501b3acf952ac855855cf65d57477266`, 1 cert `CN=Harbor-Internal-Root-CA`, NotAfter `2027-12-12T09:45:48Z`).
  - `D:\Project_DevOps\GATE2_RDS_CA_us-east-1.pem` (`b1711d12bae51838581281e23b6cb97b1074016873b4dafc80ed14002462dd77`, 3 certs `Amazon RDS us-east-1 Root CA`, NotAfter `2061-05-25`..`2121-05-25`).
- **Docker Build (`linux/amd64`, full SHA):** `BLOCKED` — Docker daemon chưa chạy (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`); chưa có Image ID mới cho tag `hub.54.156.15.26.nip.io/lab/song-management:72b0ffd1b33cc1b074ece3cc8fa4210ad7cb44ad`.
- **ADR/Contract Alignment & Dry-Run Render:** `PASS` — `deploy/phase2/` khớp ADR và Gate 2 contract (không cần chỉnh sửa code; `deploy/phase2` Pytest giữ nguyên trạng thái `SKIPPED`, dùng kết quả `76/76 PASS` từ phiên trước). Dry-run `render.py` ra `%TEMP%\phase2-dryrun-tv2-1-v2` thành công.
- **YAML Syntax Validation:** `PASS` — `yaml.safe_load_all` xác nhận 5 tài liệu (`Namespace`, `Job`, `Deployment`, `Service`, `Ingress`) hợp lệ cú pháp và khớp contract (`devops-2tier.local/role: worker`, `harbor-pull`, `traefik`, `app.13.219.24.19.nip.io`, `PGSSLMODE=verify-full`, `PGSSLROOTCERT=/etc/rds-ca/ca-bundle.pem`).
- **K8s `1.35.10` Schema Validation:** `PASS` — `kubeconform v0.8.0 -strict -summary -kubernetes-version 1.35.10` đạt `5 resources found in 3 files - Valid: 5, Invalid: 0, Errors: 0, Skipped: 0`.
- **Docker Harbor Trust Check (Read-Only):** `NOT CONFIGURED` — chưa có `ca.crt` tại `C:\Users\Cao Sang\.docker\certs.d\hub.54.156.15.26.nip.io\`, `C:\ProgramData\docker\certs.d\hub.54.156.15.26.nip.io\` hay WSL `/etc/docker/certs.d/hub.54.156.15.26.nip.io/`.
- **Blocker & Bước tiếp theo:** Bật Docker Desktop để build/kiểm chứng image `linux/amd64` theo full SHA, cấu hình Harbor CA trust cục bộ trước khi vào phiên push, và chờ TV1 bàn giao runtime (Harbor account/push approval, K3s kubeconfig/TLS Secret, RDS endpoint/DSN).
- **Batch TV2-1B (2026-12-13T06:46+07:00):**
  - **Harbor CA Trust (`%USERPROFILE%\.docker\certs.d\hub.54.156.15.26.nip.io\ca.crt`):** `PASS` — đã tồn tại, SHA-256 khớp `d9d09bd7d90453eb01c6517fa076d6a0501b3acf952ac855855cf65d57477266`.
  - **Docker Engine & Image Build (`linux/amd64`, full SHA `72b0ffd1b33cc1b074ece3cc8fa4210ad7cb44ad`):** `PASS` (cập nhật `2026-12-13T06:50+07:00`, Docker Engine `29.0.1 linux/x86_64`) — build thành công `hub.54.156.15.26.nip.io/lab/song-management:72b0ffd1b33cc1b074ece3cc8fa4210ad7cb44ad` (`Image ID`: `sha256:cdb942e51c8e2aa6504035306078adcb5b34060c9ca5f3a848f9d1dd6a5cf5e7`, `OS/Arch`: `linux/amd64`, `UID:GID`: `10001:10001`, `ExposedPorts`: `8000/tcp`, `Alembic head`: `750af730f01c`). Khép hoàn toàn các hạng mục chuẩn bị offline; chỉ còn chờ bàn giao runtime từ TV1 để push Harbor và triển khai K3s/RDS.
  - **Ingress TLS Secret & `smoke.py`:** Theo `deploy/phase2/README.md` và `adr.md`, TLS Secret cho `app.13.219.24.19.nip.io` do TV1 bàn giao (tên truyền qua `--tls-secret`, dry-run dùng `song-api-tls`) hoặc TV2 tự sinh nếu được ủy quyền; `smoke.py` xác thực HTTPS qua system trust (`ssl.create_default_context()`) và `--ca-bundle <path>`, không tắt SSL verify.

## J. Batch TV2-2A — Harbor Push & Manifest Handoff (2026-12-13)

**PASS** cho push và bàn giao TV2. TV1 phụ trách apply qua SSM. Chưa xác minh rollout.

- `TV2_INGRESS_CA.crt` PASS ở preflight trước, SHA-256 `bca5c6c1db4ca0cb07ac25ef8fdd14a92b348c13349180a217cac8730294a0fe`, không có private key. CN DevOps Phase 2 Ingress Lab CA, hết hạn 2027-03-13 03:07:05 UTC.
- Harbor HTTPS qua Python/OpenSSL 3.0.16 với CA và SAN bắt buộc đạt HTTP 200 `healthy`. Docker login, push, logout PASS sau khi dùng token ngắn hạn lấy qua OpenSSL vì Docker lỗi x509 khi tự lấy token.
- Tag `72b0ffd1b33cc1b074ece3cc8fa4210ad7cb44ad`. Digest push khớp header và SHA-256 nội dung OCI index đọc lại từ Harbor.
- `hub.54.156.15.26.nip.io/lab/song-management@sha256:cdb942e51c8e2aa6504035306078adcb5b34060c9ca5f3a848f9d1dd6a5cf5e7`
- Render ngoài Git tại `D:/Project_DevOps/handoff-tv2-2a/`. Job `song-migrate-tv2-2a-72b0ffd1-01` phải thành công trước rollout. Đối chiếu YAML với contract TV1 PASS. `kubeconform -strict -summary -kubernetes-version 1.35.10` đạt 5/5 valid, 0 invalid, 0 errors, 0 skipped.

| Manifest | SHA-256 |
|---|---|
| `00-namespace.yaml` | `9b171b092c10da3a16265310ec24235af212915b0e24d8e4c8eeb424e9b1f8ce` |
| `10-migration.yaml` | `73266cd12270961ee40d7bcbb7e004174d64b7a187b3082f5614aa8d698e6968` |
| `20-workload.yaml` | `033d22044bb76fa5edd263a0f97d1943c457861febb624c1f85c1a374840e0a8` |

## K. Batch TV2-2B — Live HTTPS Smoke, CRUD & Persistence (2026-12-13)

**PASS** cho kiểm thử runtime TV2 qua `https://app.13.219.24.19.nip.io`. Mốc giờ UTC+7. Bằng chứng này cập nhật trạng thái lịch sử ở các mục trước.

- **TV1** theo `GATE2_PLATFORM_DEPLOYMENT_REPORT.md`, `TV2_2A_DEPLOYMENT_REPORT.md` và xác nhận thay Pod. Namespace `song-management`, Job `song-migrate-tv2-2a-72b0ffd1-01` Complete, exit 0 trên Worker. PostgreSQL 16.16 `songs_db`, Alembic head `750af730f01c`. Grants exit 0, `songs_app` dùng TLS verify-full, CRUD trên `public.song`, USAGE sequence và chỉ SELECT trên ledger Alembic.
- **Image** `hub.54.156.15.26.nip.io/lab/song-management@sha256:cdb942e51c8e2aa6504035306078adcb5b34060c9ca5f3a848f9d1dd6a5cf5e7`. TV1 đối chiếu CRI trên Pod migration và Pod API ban đầu.
- **TV2 · 16:08:25–16:08:36**. Python OpenSSL TLS 1.3 xác minh CA và SAN với `TV2_INGRESS_CA.crt`. `smoke.py health` trả 200 và `{"status":"ok"}` cho live và ready. `crud` ID 1 đạt POST 201, GET list/item 200, PUT 200, GET cập nhật 200, DELETE 204 và GET 404. `seed` tạo ID 2 với POST 201, `check` đọc lại 200 đúng payload.
- **TV1 · Deployment song-api**. Pod cũ `song-api-996cfffc5-wlh29` (UID `b32cb8d8-293b-408b-ab5b-490c968e6a1c`) được thay bằng `song-api-996cfffc5-pqjcx` (UID `bf371b72-abf8-4251-a641-36fc412993fc`), 1/1 Ready trên `k3s-worker`.
- **TV2 · 16:14:17–16:14:23**. TLS 1.3, CA và SAN PASS. Live và ready đều 200, status ok. `smoke.py check --cleanup --allow-test-writes` với record ngoài Git xác nhận GET `/songs/2` 200, giữ nguyên `phase2-smoke-168ba6ab24574cf188b4afb3b622379d`, artist `Phase 2 smoke`, year 2021. DELETE 204 rồi GET 404 với `Song not found`. Đã dọn cả hai bản ghi test.

| Tiêu chí | Trạng thái | Bằng chứng và phần cần bổ sung |
|---|---|---|
| A08 | PASS | Harbor HTTPS, CA/SAN, push và digest mục J, pull trên Worker theo TV1. Bổ sung ảnh UI Harbor cho hồ sơ nghiệm thu. |
| A09 | PARTIAL | TV1 ghi nhận hai node Ready và ServiceLB chỉ trên Server. Cần bằng chứng SG thực tế xác nhận Worker không nhận inbound Internet. |
| A10 | PASS | TV1 xác nhận Worker pull qua TLS trong VPC, sự kiện pull và CRI khớp digest. |
| A11 | PASS | Job trên Worker thành công, schema và grants theo TV1. |
| A12 | PASS | Hai probe và CRUD qua Ingress đạt đúng HTTP contract. |
| A13 | PASS | UID Pod thay đổi, dữ liệu ID 2 giữ nguyên, cleanup xác nhận 404. |

TV2 chỉ cập nhật báo cáo này. Không gọi AWS API hoặc kubectl. Cần đối chiếu bằng chứng TV1 còn thiếu trước khi chốt `REPORT_PHASE2_ACCEPTANCE.md`.
