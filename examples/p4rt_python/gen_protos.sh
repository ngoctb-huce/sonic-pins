#!/bin/bash
# Sinh mã Python (protobuf + gRPC) cho P4Runtime vào thư mục ./gen
# Dùng các file .proto mà Bazel đã tải về khi build sonic-pins,
# nên phiên bản P4Runtime khớp với p4rt_app đang chạy trên switch.
#
# Cách dùng:  ./gen_protos.sh [thư_mục_gốc_proto]
#   Mặc định tìm external/p4runtime+/proto trong cache Bazel của user hiện tại.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROTO_ROOT="${1:-}"
if [[ -z "${PROTO_ROOT}" ]]; then
  PROTO_ROOT="$(find "${HOME}/.cache/bazel" -maxdepth 5 -type d \
      -path '*/external/p4runtime+/proto' 2>/dev/null | head -1)"
fi
if [[ ! -f "${PROTO_ROOT}/p4/v1/p4runtime.proto" ]]; then
  echo "Không tìm thấy p4/v1/p4runtime.proto trong '${PROTO_ROOT}'." >&2
  echo "Hãy build sonic-pins bằng Bazel trước, hoặc truyền đường dẫn thư mục proto." >&2
  exit 1
fi

OUT="${DIR}/gen"
rm -rf "${OUT}"
mkdir -p "${OUT}"
python3 -m grpc_tools.protoc -I"${PROTO_ROOT}" \
  --python_out="${OUT}" --grpc_python_out="${OUT}" \
  "${PROTO_ROOT}/p4/v1/p4runtime.proto" \
  "${PROTO_ROOT}/p4/v1/p4data.proto" \
  "${PROTO_ROOT}/p4/config/v1/p4info.proto" \
  "${PROTO_ROOT}/p4/config/v1/p4types.proto" \
  "${PROTO_ROOT}/google/rpc/status.proto"

# Không tạo __init__.py: p4/ và google/ được nạp như namespace package,
# để không che mất package google.protobuf đã cài sẵn.
echo "Đã sinh mã Python vào ${OUT} (từ ${PROTO_ROOT})"
