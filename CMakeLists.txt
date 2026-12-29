cmake_minimum_required(VERSION 3.0.2)
project(fs150_description)

find_package(catkin REQUIRED)

catkin_package(INCLUDE_DIRS include)

if(CATKIN_ENABLE_TESTING)
  find_package(PythonInterp REQUIRED)
  add_test(
    NAME fs150_visual_assets
    COMMAND ${PYTHON_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/test/test_visual_assets.py
  )
  add_test(
    NAME fs150_photo_assets
    COMMAND ${PYTHON_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/test/test_photo_assets.py
  )
endif()

install(DIRECTORY meshes urdf models
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)

install(DIRECTORY include/${PROJECT_NAME}/
  DESTINATION ${CATKIN_PACKAGE_INCLUDE_DESTINATION}
)

install(FILES modeling/visual_variants.json
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/modeling
)

install(FILES ASSET_SHA256SUMS LICENSE NOTICE MODEL_ASSET_NOTICE.md
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)
install(DIRECTORY LICENSES DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION})
