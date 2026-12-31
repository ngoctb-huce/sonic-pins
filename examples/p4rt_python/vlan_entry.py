#!/usr/bin/env python3
"""Ví dụ đơn giản: dùng P4Runtime (gRPC) để thêm entry vào bảng VLAN của
chương trình SAI-P4 middleblock trên switch SONiC/PINS.

Các bước chương trình thực hiện:
  1. Mở StreamChannel và gửi MasterArbitrationUpdate để trở thành controller
     chính (primary) cho device_id đã cho.
  2. Kiểm tra switch đã có pipeline (P4Info) chưa. Nếu chưa và có cờ
     --push-pipeline thì đẩy P4Info middleblock lên.
  3. Write INSERT (hoặc DELETE) một entry vào bảng `vlan_table`, và tùy chọn
     một entry vào `vlan_membership_table` để thêm port vào VLAN.
  4. Read lại bảng `vlan_table` để kiểm tra.

Trước khi chạy:  ./gen_protos.sh   (sinh mã Python cho P4Runtime vào ./gen)

Ví dụ:
  # Chỉ in ra các request, không kết nối tới switch
  ./vlan_entry.py --dry-run --vlan-id 200 --port Ethernet8

  # Tạo VLAN 200 và thêm Ethernet8 vào VLAN dạng tagged
  ./vlan_entry.py --vlan-id 200 --port Ethernet8 --tagged

  # Xóa lại
  ./vlan_entry.py --vlan-id 200 --port Ethernet8 --delete
"""

import argparse
import os
import queue
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Thêm ./gen vào CUỐI sys.path để không che mất google.protobuf đã cài sẵn.
sys.path.append(os.path.join(HERE, "gen"))

try:
  import grpc
  from google.protobuf import text_format
  from google.rpc import status_pb2
  from p4.config.v1 import p4info_pb2
  from p4.v1 import p4runtime_pb2, p4runtime_pb2_grpc
except ImportError as e:
  sys.exit(f"Thiếu thư viện ({e}). Hãy chạy ./gen_protos.sh trước "
           "và cài grpcio + protobuf.")

DEFAULT_P4INFO = os.path.normpath(os.path.join(
    HERE, "..", "..", "sai_p4", "instantiations", "google",
    "middleblock.p4info.pb.txt"))


# ---------------------------------------------------------------------------
# Tiện ích P4Info: tra ID theo tên, để không phải hard-code ID.
# ---------------------------------------------------------------------------
class P4InfoHelper:

  def __init__(self, path):
    self.p4info = p4info_pb2.P4Info()
    with open(path) as f:
      text_format.Parse(f.read(), self.p4info)

  def table(self, name):
    for t in self.p4info.tables:
      if name in (t.preamble.name, t.preamble.alias):
        return t
    raise KeyError(f"Không có bảng '{name}' trong P4Info")

  def action_id(self, name):
    for a in self.p4info.actions:
      if name in (a.preamble.name, a.preamble.alias):
        return a.preamble.id
    raise KeyError(f"Không có action '{name}' trong P4Info")

  @staticmethod
  def match_field_id(table, name):
    for m in table.match_fields:
      if m.name == name:
        return m.id
    raise KeyError(f"Bảng '{table.preamble.alias}' không có trường '{name}'")


def encode_int(value, bitwidth):
  """Mã hóa số nguyên theo dạng chuẩn (canonical) của P4Runtime:
  big-endian, bỏ các byte 0 thừa ở đầu (giá trị 0 là b'\\x00')."""
  if not 0 <= value < (1 << bitwidth):
    raise ValueError(f"{value} không vừa {bitwidth} bit")
  return value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big")


# ---------------------------------------------------------------------------
# Tạo các table entry.
# ---------------------------------------------------------------------------
def vlan_table_entry(helper, vlan_id):
  t = helper.table("vlan_table")
  e = p4runtime_pb2.TableEntry(table_id=t.preamble.id)
  m = e.match.add(field_id=helper.match_field_id(t, "vlan_id"))
  m.exact.value = encode_int(vlan_id, 12)
  e.action.action.action_id = helper.action_id("no_action")
  return e


def vlan_membership_entry(helper, vlan_id, port, tagged):
  t = helper.table("vlan_membership_table")
  e = p4runtime_pb2.TableEntry(table_id=t.preamble.id)
  m = e.match.add(field_id=helper.match_field_id(t, "vlan_id"))
  m.exact.value = encode_int(vlan_id, 12)
  # `port` có kiểu port_id_t, được dịch sang chuỗi (sdn_string): gửi tên
  # port SONiC, ví dụ "Ethernet8". Nếu p4rt chạy với --use_port_ids thì
  # gửi ID của port dưới dạng chuỗi, ví dụ "3".
  m = e.match.add(field_id=helper.match_field_id(t, "port"))
  m.exact.value = port.encode()
  e.action.action.action_id = helper.action_id(
      "make_tagged_member" if tagged else "make_untagged_member")
  return e


# ---------------------------------------------------------------------------
# Kết nối P4Runtime.
# ---------------------------------------------------------------------------
class P4RuntimeClient:

  def __init__(self, address, device_id, election_id):
    self.device_id = device_id
    self.election_id = p4runtime_pb2.Uint128(high=0, low=election_id)
    self.channel = grpc.insecure_channel(address)
    self.stub = p4runtime_pb2_grpc.P4RuntimeStub(self.channel)
    self._requests = queue.Queue()
    self._stream = None

  def become_primary(self, timeout=10):
    """Mở StreamChannel và gửi yêu cầu arbitration. Stream phải được giữ mở
    suốt phiên làm việc, nếu đóng thì switch coi như controller đã rời đi."""
    req = p4runtime_pb2.StreamMessageRequest()
    req.arbitration.device_id = self.device_id
    req.arbitration.election_id.CopyFrom(self.election_id)
    self._requests.put(req)
    self._stream = self.stub.StreamChannel(
        iter(self._requests.get, None), timeout=None)
    try:
      resp = next(self._stream)
    except grpc.RpcError as e:
      sys.exit(f"Arbitration thất bại: {e.code().name}: {e.details()}")
    status = resp.arbitration.status
    if status.code != grpc.StatusCode.OK.value[0]:
      sys.exit("Không trở thành primary (có controller khác với election_id "
               f"cao hơn?): code={status.code} {status.message}")
    print(f"✓ Đã là controller chính cho device_id={self.device_id}")

  def get_p4info(self):
    req = p4runtime_pb2.GetForwardingPipelineConfigRequest(
        device_id=self.device_id,
        response_type=p4runtime_pb2.GetForwardingPipelineConfigRequest.P4INFO_AND_COOKIE)
    resp = self.stub.GetForwardingPipelineConfig(req)
    return resp.config.p4info if resp.config.HasField("p4info") else None

  def set_pipeline(self, p4info):
    req = p4runtime_pb2.SetForwardingPipelineConfigRequest(
        device_id=self.device_id,
        election_id=self.election_id,
        action=p4runtime_pb2.SetForwardingPipelineConfigRequest.RECONCILE_AND_COMMIT)
    # PINS chỉ cần P4Info, không cần p4_device_config.
    req.config.p4info.CopyFrom(p4info)
    self.stub.SetForwardingPipelineConfig(req)

  def write(self, update_type, entries):
    req = p4runtime_pb2.WriteRequest(
        device_id=self.device_id, election_id=self.election_id)
    for e in entries:
      u = req.updates.add(type=update_type)
      u.entity.table_entry.CopyFrom(e)
    self.stub.Write(req)

  def read_table(self, table_id):
    req = p4runtime_pb2.ReadRequest(device_id=self.device_id)
    req.entities.add().table_entry.table_id = table_id
    for resp in self.stub.Read(req):
      for ent in resp.entities:
        yield ent.table_entry

  def close(self):
    self._requests.put(None)  # kết thúc stream
    self.channel.close()


def explain_write_error(err):
  """Lỗi của Write chứa google.rpc.Status, trong đó mỗi update có một
  p4.v1.Error riêng. In ra lý do cụ thể của từng update."""
  print(f"✗ Write thất bại: {err.code().name}: {err.details()}")
  for key, value in (err.trailing_metadata() or ()):
    if key != "grpc-status-details-bin":
      continue
    status = status_pb2.Status.FromString(value)
    for i, detail in enumerate(status.details):
      p4err = p4runtime_pb2.Error()
      if detail.Unpack(p4err) and p4err.canonical_code != 0:
        print(f"  update #{i}: {code_name(p4err.canonical_code)}: "
              f"{p4err.message}")


def code_name(code):
  for c in grpc.StatusCode:
    if c.value[0] == code:
      return c.name
  return str(code)


# ---------------------------------------------------------------------------
def main():
  ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  ap.add_argument("--addr", default="localhost:9559",
                  help="địa chỉ P4Runtime server (mặc định %(default)s)")
  ap.add_argument("--device-id", type=int, default=1,
                  help="phải trùng NODE_CFG|integrated_circuit0 node-id "
                       "(mặc định %(default)s)")
  ap.add_argument("--election-id", type=int, default=1)
  ap.add_argument("--p4info", default=DEFAULT_P4INFO)
  ap.add_argument("--vlan-id", type=int, default=200,
                  help="1..4094 (mặc định %(default)s)")
  ap.add_argument("--port", help="thêm port này vào VLAN, ví dụ Ethernet8")
  mode = ap.add_mutually_exclusive_group()
  mode.add_argument("--tagged", dest="tagged", action="store_true",
                    default=True, help="port là thành viên tagged (mặc định)")
  mode.add_argument("--untagged", dest="tagged", action="store_false")
  ap.add_argument("--delete", action="store_true",
                  help="xóa entry thay vì thêm")
  ap.add_argument("--push-pipeline", action="store_true",
                  help="đẩy P4Info lên nếu switch chưa có pipeline")
  ap.add_argument("--dry-run", action="store_true",
                  help="chỉ in request, không kết nối switch")
  args = ap.parse_args()

  if not 1 <= args.vlan_id <= 4094:
    sys.exit("vlan_id phải trong khoảng 1..4094 (bảng cấm 0 và 4095)")

  helper = P4InfoHelper(args.p4info)
  entries = [vlan_table_entry(helper, args.vlan_id)]
  if args.port:
    entries.append(
        vlan_membership_entry(helper, args.vlan_id, args.port, args.tagged))
  # Khi xóa phải xóa membership trước, vì nó tham chiếu (@refers_to) tới
  # vlan_table.
  if args.delete:
    entries.reverse()
  update_type = (p4runtime_pb2.Update.DELETE if args.delete
                 else p4runtime_pb2.Update.INSERT)

  if args.dry_run:
    req = p4runtime_pb2.WriteRequest(device_id=args.device_id)
    req.election_id.low = args.election_id
    for e in entries:
      req.updates.add(type=update_type).entity.table_entry.CopyFrom(e)
    print(text_format.MessageToString(req))
    return

  client = P4RuntimeClient(args.addr, args.device_id, args.election_id)
  try:
    client.become_primary()

    installed = client.get_p4info()
    if installed is None or not installed.tables:
      if not args.push_pipeline:
        sys.exit("Switch chưa có pipeline P4. Chạy lại với --push-pipeline "
                 "để đẩy P4Info middleblock lên.")
      client.set_pipeline(helper.p4info)
      print(f"✓ Đã đẩy P4Info: {args.p4info}")
    elif installed.SerializeToString(deterministic=True) != \
        helper.p4info.SerializeToString(deterministic=True):
      print("! Cảnh báo: P4Info trên switch khác file --p4info. "
            "ID bảng/action có thể không khớp.")

    # Gửi từng entry trong một Write riêng: P4Runtime không bảo đảm thứ tự
    # xử lý các update trong cùng một batch, mà membership phụ thuộc vlan.
    for e in entries:
      try:
        client.write(update_type, [e])
      except grpc.RpcError as err:
        explain_write_error(err)
        sys.exit(1)
    verb = "Đã xóa" if args.delete else "Đã thêm"
    print(f"✓ {verb} {len(entries)} entry (VLAN {args.vlan_id}"
          f"{', port ' + args.port if args.port else ''})")

    vlan_table_id = helper.table("vlan_table").preamble.id
    print("Các entry hiện có trong vlan_table:")
    for e in client.read_table(vlan_table_id):
      print(f"  vlan_id={int.from_bytes(e.match[0].exact.value, 'big')}")
  except grpc.RpcError as e:
    sys.exit(f"Lỗi gRPC: {e.code().name}: {e.details()}")
  finally:
    client.close()


if __name__ == "__main__":
  main()
