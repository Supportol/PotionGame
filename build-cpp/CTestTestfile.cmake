# CMake generated Testfile for 
# Source directory: C:/Users/Supportol_228/Desktop/PotionGame
# Build directory: C:/Users/Supportol_228/Desktop/PotionGame/build-cpp
# 
# This file includes the relevant testing commands required for 
# testing this directory and lists subdirectories to be tested as well.
if(CTEST_CONFIGURATION_TYPE MATCHES "^([Dd][Ee][Bb][Uu][Gg])$")
  add_test("gameplay_save_and_layout" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp/Debug/potion_checks.exe" "C:/Users/Supportol_228/Desktop/PotionGame" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp")
  set_tests_properties("gameplay_save_and_layout" PROPERTIES  _BACKTRACE_TRIPLES "C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;37;add_test;C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;0;")
elseif(CTEST_CONFIGURATION_TYPE MATCHES "^([Rr][Ee][Ll][Ee][Aa][Ss][Ee])$")
  add_test("gameplay_save_and_layout" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp/Release/potion_checks.exe" "C:/Users/Supportol_228/Desktop/PotionGame" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp")
  set_tests_properties("gameplay_save_and_layout" PROPERTIES  _BACKTRACE_TRIPLES "C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;37;add_test;C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;0;")
elseif(CTEST_CONFIGURATION_TYPE MATCHES "^([Mm][Ii][Nn][Ss][Ii][Zz][Ee][Rr][Ee][Ll])$")
  add_test("gameplay_save_and_layout" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp/MinSizeRel/potion_checks.exe" "C:/Users/Supportol_228/Desktop/PotionGame" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp")
  set_tests_properties("gameplay_save_and_layout" PROPERTIES  _BACKTRACE_TRIPLES "C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;37;add_test;C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;0;")
elseif(CTEST_CONFIGURATION_TYPE MATCHES "^([Rr][Ee][Ll][Ww][Ii][Tt][Hh][Dd][Ee][Bb][Ii][Nn][Ff][Oo])$")
  add_test("gameplay_save_and_layout" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp/RelWithDebInfo/potion_checks.exe" "C:/Users/Supportol_228/Desktop/PotionGame" "C:/Users/Supportol_228/Desktop/PotionGame/build-cpp")
  set_tests_properties("gameplay_save_and_layout" PROPERTIES  _BACKTRACE_TRIPLES "C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;37;add_test;C:/Users/Supportol_228/Desktop/PotionGame/CMakeLists.txt;0;")
else()
  add_test("gameplay_save_and_layout" NOT_AVAILABLE)
endif()
