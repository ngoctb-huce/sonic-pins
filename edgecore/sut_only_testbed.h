#ifndef PINS_EDGECORE_SUT_ONLY_TESTBED_H_
#define PINS_EDGECORE_SUT_ONLY_TESTBED_H_

#include <cstdint>
#include <memory>
#include <string>
#include <utility>

#include "absl/status/status.h"
#include "absl/status/statusor.h"
#include "absl/strings/string_view.h"
#include "github.com/openconfig/gnmi/proto/gnmi/gnmi.grpc.pb.h"
#include "grpcpp/create_channel.h"
#include "grpcpp/security/credentials.h"
#include "p4/v1/p4runtime.grpc.pb.h"
#include "p4_infra/p4_runtime/p4_runtime_session.h"
#include "thinkit/bazel_test_environment.h"
#include "thinkit/mirror_testbed.h"
#include "thinkit/mirror_testbed_fixture.h"
#include "thinkit/switch.h"

namespace pins_test {

// A switch reachable over plaintext gRPC. Deliberately exposes only P4Runtime
// and gNMI: the gNOI stubs stay unimplemented so that no test can reboot or
// factory-reset the device.
class DirectSwitch : public thinkit::Switch {
 public:
  DirectSwitch(std::string chassis_name, uint32_t device_id,
               std::string p4rt_address, std::string gnmi_address)
      : chassis_name_(std::move(chassis_name)),
        device_id_(device_id),
        p4rt_address_(std::move(p4rt_address)),
        gnmi_address_(std::move(gnmi_address)) {}

  const std::string& ChassisName() override { return chassis_name_; }
  uint32_t DeviceId() override { return device_id_; }

  absl::StatusOr<std::unique_ptr<p4::v1::P4Runtime::StubInterface>>
  CreateP4RuntimeStub() override {
    return p4::v1::P4Runtime::NewStub(grpc::CreateCustomChannel(
        p4rt_address_, grpc::InsecureChannelCredentials(),
        p4_runtime::GrpcChannelArgumentsForP4rt()));
  }

  absl::StatusOr<std::unique_ptr<gnmi::gNMI::StubInterface>> CreateGnmiStub()
      override {
    return gnmi::gNMI::NewStub(grpc::CreateChannel(
        gnmi_address_, grpc::InsecureChannelCredentials()));
  }

 private:
  std::string chassis_name_;
  uint32_t device_id_;
  std::string p4rt_address_;
  std::string gnmi_address_;
};

// A MirrorTestbed backed by one physical switch. `ControlSwitch()` returns the
// same object as `Sut()`, so tests that really need a second switch must not
// be run on it; tests that support a single switch can detect this with
// `&Sut() == &ControlSwitch()`.
class SutOnlyTestbed : public thinkit::MirrorTestbedInterface,
                       private thinkit::MirrorTestbed {
 public:
  explicit SutOnlyTestbed(DirectSwitch sut)
      : sut_(std::move(sut)), environment_(/*mask_known_failures=*/false) {}

  void SetUp() override {}
  void TearDown() override {}

  thinkit::MirrorTestbed& GetMirrorTestbed() override { return *this; }

  absl::Status SaveSwitchLogs(absl::string_view) override {
    return absl::OkStatus();
  }
  void ExpectLinkFlaps() override {}

 private:
  thinkit::Switch& ControlSwitch() override { return sut_; }
  thinkit::Switch& Sut() override { return sut_; }
  thinkit::TestEnvironment& Environment() override { return environment_; }

  DirectSwitch sut_;
  thinkit::BazelTestEnvironment environment_;
};

}  // namespace pins_test

#endif  // PINS_EDGECORE_SUT_ONLY_TESTBED_H_
