// Runs sonic-pins tests that need only one switch against a real SONiC/P4RT
// device, e.g. the switch this binary is running on.
//
// WARNING: these tests are destructive. They take P4Runtime primary
// arbitration, clear every P4RT table entry and (re)push the P4Info.

#include <cstdint>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <vector>

#include "absl/flags/flag.h"
#include "absl/flags/parse.h"
#include "absl/log/check.h"
#include "absl/log/log.h"
#include "edgecore/sut_only_testbed.h"
#include "gtest/gtest.h"
#include "p4/config/v1/p4info.pb.h"
#include "tests/forwarding/arbitration_test.h"
#include "tests/forwarding/p4info_push_test.h"
#include "tests/lib/p4info_helper.h"

ABSL_FLAG(std::string, p4rt_address, "localhost:9559",
          "Plaintext gRPC address of the P4Runtime server.");
ABSL_FLAG(std::string, gnmi_address, "localhost:8080",
          "Plaintext gRPC address of the gNMI server.");
ABSL_FLAG(uint32_t, device_id, 183807201,
          "P4Runtime device ID (the p4rt tools default to 183807201).");
ABSL_FLAG(std::string, chassis_name, "localhost",
          "Name used for the switch in logs and artifacts.");
ABSL_FLAG(bool, i_understand_tests_clear_p4rt_entries, false,
          "Must be set: the tests clear all P4RT entries on the switch.");

namespace {

std::shared_ptr<thinkit::MirrorTestbedInterface> MakeTestbed() {
  return std::make_shared<pins_test::SutOnlyTestbed>(pins_test::DirectSwitch(
      absl::GetFlag(FLAGS_chassis_name), absl::GetFlag(FLAGS_device_id),
      absl::GetFlag(FLAGS_p4rt_address), absl::GetFlag(FLAGS_gnmi_address)));
}

// Reads the P4Info currently loaded on the switch so the tests exercise the
// pipeline that is already installed.
p4::config::v1::P4Info CurrentP4Info(thinkit::MirrorTestbedInterface& testbed) {
  auto p4info = pins::GetP4InfoFromSUT(testbed.GetMirrorTestbed().Sut());
  if (!p4info.ok()) {
    LOG(FATAL) << "Cannot read the P4Info from "
               << absl::GetFlag(FLAGS_p4rt_address) << ": " << p4info.status();
  }
  return *p4info;
}

std::vector<pins::ArbitrationTestParams> ArbitrationParams() {
  return {pins::ArbitrationTestParams{
      .mirror_testbed = MakeTestbed(),
      .gnmi_config = std::nullopt,
      .p4info = std::nullopt,
  }};
}

std::vector<pins::P4InfoPushTestParams> P4InfoPushParams() {
  std::shared_ptr<thinkit::MirrorTestbedInterface> testbed = MakeTestbed();
  return {pins::P4InfoPushTestParams{
      .description = "CurrentPipeline",
      .mirror_testbed = testbed,
      .gnmi_config = std::nullopt,
      .p4info = CurrentP4Info(*testbed),
  }};
}

// gtest evaluates these generators after InitGoogleTest, i.e. after main()
// has parsed the flags above.
INSTANTIATE_TEST_SUITE_P(Edgecore, pins::ArbitrationTestFixture,
                         testing::ValuesIn(ArbitrationParams()));
INSTANTIATE_TEST_SUITE_P(Edgecore, pins::P4InfoPushTestFixture,
                         testing::ValuesIn(P4InfoPushParams()));

}  // namespace

int main(int argc, char** argv) {
  std::vector<char*> positional;
  std::vector<char*> unrecognized;
  absl::ParseAbseilFlagsOnly(argc, argv, positional, unrecognized);
  if (!absl::GetFlag(FLAGS_i_understand_tests_clear_p4rt_entries)) {
    std::cerr << "Refusing to run: these tests clear all P4RT entries on "
              << absl::GetFlag(FLAGS_p4rt_address)
              << ".\nRe-run with --i_understand_tests_clear_p4rt_entries.\n";
    return 2;
  }
  int gtest_argc = static_cast<int>(unrecognized.size());
  testing::InitGoogleTest(&gtest_argc, unrecognized.data());
  return RUN_ALL_TESTS();
}
