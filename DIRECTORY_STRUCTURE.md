# Cấu trúc thư mục dự án SONIC-PINS

Dự án **PINS Infrastructure** (P4 Integrated Network Stack) cung cấp cơ sở hạ tầng và thư viện để kiểm thử các switch P4 chạy hệ điều hành SONiC.

## 📂 Thư mục gốc (Root files)

| File/Thư mục | Ý nghĩa |
|-------------|---------|
| `.bazelrc`, `.bazelversion`, `WORKSPACE.bazel`, `BUILD.bazel` | Cấu hình hệ thống build Bazel |
| `README.md` | Tài liệu mô tả dự án |
| `CONTRIBUTING.md` | Hướng dẫn đóng góp cho dự án |
| `LICENSE` | Giấy phép sử dụng |
| `format.sh` | Script format code |
| `install_dependencies.sh` | Script cài đặt các thư viện phụ thuộc |
| `pins_infra_deps.bzl` | Định nghĩa các dependencies của Bazel |
| `alpine_switch.h` | Header file cho Alpine switch |

---

## 📁 Thư mục chính

### 1. `p4_pdpi/` - P4 Program Dependent Protobuf Interface

Thư viện chuyển đổi giữa các biểu diễn P4Runtime:
- **PI (Program-Independent)**: Sử dụng ID số, khó đọc cho người
- **PD (Program-Dependent)**: Sử dụng tên, dễ đọc hơn

Chứa:
- `ir.h/cc`: Intermediate Representation (biểu diễn trung gian)
- `p4_runtime_session.h/cc`: Quản lý phiên P4Runtime
- `packetlib/`: Thư viện xử lý packet
- `netaddr/`: Thư viện địa chỉ mạng
- `string_encodings/`: Mã hóa chuỗi
- `sequencing.h/cc`: Sắp xếp thứ tự các entry

---

### 2. `p4rt_app/` - SONiC P4Runtime Application

Ứng dụng gRPC service hỗ trợ giao diện P4Runtime cho switch chạy SONiC:
- `p4runtime/`: Xử lý P4Runtime protocol
- `sonic/`: Tích hợp với SONiC OS
- `event_monitoring/`: Giám sát sự kiện
- `scripts/`: Scripts hỗ trợ
- `tests/`: Unit tests và component tests
- `utils/`: Tiện ích chung

---

### 3. `p4_symbolic/` - Symbolic Execution cho P4

Công cụ thực thi symbolic cho chương trình P4:
- `bmv2/`: Tích hợp với BMv2 (Behavioral Model v2)
- `ir/`: Intermediate Representation
- `symbolic/`: Logic thực thi symbolic
- `sai/`: Tích hợp SAI (Switch Abstraction Interface)
- `packet_synthesizer/`: Tổng hợp packet
- `z3_util.h/cc`: Tiện ích cho Z3 SMT solver

---

### 4. `p4_fuzzer/` - P4 Fuzzing Tool

Công cụ fuzzing để kiểm thử P4 programs:
- `fuzz_util.h/cc`: Tiện ích fuzzing
- `mutation.h/cc`: Logic đột biến
- `switch_state.h/cc`: Quản lý trạng thái switch
- `constraints.h/cc`: Xử lý ràng buộc
- `oracle_util.h/cc`: Oracle để kiểm tra kết quả
- `fuzzer.proto`: Định nghĩa protobuf cho fuzzer

---

### 5. `dvaas/` - Dataplane Validation as a Service

Framework xác nhận dataplane:
- `dataplane_validation.h/cc`: Logic xác nhận dataplane
- `test_vector.h/cc`: Vector kiểm thử
- `packet_injection.h/cc`: Injection packet
- `traffic_generator.h/cc`: Tạo traffic
- `port_id_map.h/cc`: Ánh xạ port ID
- `test_insights.h/cc`: Phân tích kết quả test

---

### 6. `thinkit/` - Test Infrastructure Kit

Bộ interface định nghĩa cách truy cập hệ thống đang test:
- `switch.h`: Interface cho switch
- `generic_testbed.h`: Testbed chung
- `mirror_testbed.h`: Mirror testbed
- `control_device.h`: Thiết bị điều khiển
- `ssh_client.h`: SSH client
- `test_environment.h`: Môi trường test
- `mock_*.h`: Các mock objects cho testing
- `proto/`: Protobuf definitions

---

### 7. `tests/` - Integration Tests

Các test tích hợp cho hệ thống:
- `forwarding/`: Test forwarding
- `gnmi/`: Test gNMI interface
- `gnoi/`: Test gNOI interface  
- `integration/`: Test tích hợp
- `qos/`: Test Quality of Service
- `sflow/`: Test sFlow
- `mtu_tests/`: Test MTU
- `packet_capture/`: Test bắt packet
- `lib/`: Thư viện test chung

---

### 8. `sai_p4/` - SAI P4 Programs

Chương trình P4 cho Switch Abstraction Interface:
- `fixed/`: Các module P4 cố định
  - `headers.p4`: Định nghĩa headers
  - `parser.p4`: Parser
  - `routing.p4`: Routing logic
  - `mirroring.p4`: Mirroring
  - `packet_io.p4`: Packet I/O
  - `l3_admit.p4`: L3 admission
  - `vlan.p4`: VLAN handling
- `instantiations/`: Các cấu hình instantiation cụ thể
- `tools/`: Công cụ hỗ trợ

---

### 9. `gutil/` - General Utilities

Thư viện tiện ích chung:
- `status.h/cc`: Xử lý status/error
- `proto.h/cc`: Tiện ích protobuf
- `collections.h`: Xử lý collections
- `io.h/cc`: Input/Output
- `testing.h/cc`: Tiện ích testing
- `timer.h`: Timer utilities
- `version.h/cc`: Quản lý version

---

### 10. `lib/` - Common Libraries

Thư viện chung cho các tests:
- `basic_switch.h`: Interface switch cơ bản
- `basic_traffic/`: Traffic utilities
- `gnmi/`: gNMI helpers
- `gnoi/`: gNOI helpers
- `p4rt/`: P4Runtime helpers
- `ixia_helper.h/cc`: Tích hợp với Ixia traffic generator
- `validator/`: Validation utilities
- `utils/`: Tiện ích chung

---

### 11. `bazel/` - Bazel Build Configurations

Cấu hình build cho các dependencies bên ngoài:
- `BUILD.gmp.bazel`: Build GNU MP library
- `BUILD.jsoncpp.bazel`: Build JsonCpp
- `BUILD.z3.bazel`: Build Z3 SMT solver
- `BUILD.libprotobuf_mutator.bazel`: Build protobuf mutator
- `patches/`: Các patch cho dependencies

---

## 📊 Tổng quan kiến trúc

```
sonic-pins/
├── Core Libraries
│   ├── p4_pdpi/      → Chuyển đổi P4Runtime PI/PD
│   ├── gutil/        → Tiện ích chung
│   └── lib/          → Thư viện testing chung
│
├── Applications
│   └── p4rt_app/     → P4Runtime service cho SONiC
│
├── Testing Tools
│   ├── dvaas/        → Dataplane validation
│   ├── p4_fuzzer/    → Fuzzing P4 programs
│   ├── p4_symbolic/  → Symbolic execution
│   ├── thinkit/      → Test infrastructure interfaces
│   └── tests/        → Integration tests
│
├── P4 Programs
│   └── sai_p4/       → SAI P4 programs
│
└── Build System
    └── bazel/        → Bazel configurations
```

---

## 🔗 Liên kết hữu ích

- [P4Runtime Specification](https://p4.org/p4-spec/p4runtime/main/P4Runtime-Spec.html)
- [SONiC Documentation](https://github.com/sonic-net/SONiC)
- [SAI (Switch Abstraction Interface)](https://github.com/opencomputeproject/SAI)
- [Bazel Build System](https://bazel.build/)
