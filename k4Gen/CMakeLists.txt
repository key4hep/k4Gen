################################################################################
# Package: k4Gen
################################################################################

find_package(HepMC3 REQUIRED)
find_package(Pythia8 COMPONENTS pythia8 pythia8tohepmc)
find_package(HepPDT REQUIRED)
find_package(EvtGen REQUIRED)

file(GLOB k4gen_plugin_sources src/components/*.cpp)
gaudi_add_module(k4Gen
                 SOURCES ${k4gen_plugin_sources}
                 LINK Gaudi::GaudiKernel 
                      ${HEPMC3_LIBRARIES}
                      k4FWCore::k4FWCore
                      HepPDT::heppdt
                      EvtGen::EvtGen
                      EvtGen::EvtGenExternal
                      EDM4HEP::edm4hep
                      ROOT::Hist
                      )

target_include_directories(k4Gen PUBLIC ${PYTHIA8_INCLUDE_DIRS} 
                                        ${HEPMC3_INCLUDE_DIR}
					${HEPMC_INCLUDE_DIR}
  $<BUILD_INTERFACE:${CMAKE_CURRENT_LIST_DIR}/include>
  $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>)


install(TARGETS k4Gen
  EXPORT k4GenTargets
  RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}" COMPONENT bin
  LIBRARY DESTINATION "${CMAKE_INSTALL_LIBDIR}" COMPONENT shlib
  COMPONENT dev)


include(CTest)

function(set_test_env _testname)
  set_property(TEST ${_testname} APPEND PROPERTY ENVIRONMENT
    LD_LIBRARY_PATH=${CMAKE_BINARY_DIR}:$<TARGET_FILE_DIR:k4Gen>:$<TARGET_FILE_DIR:ROOT::Core>:$<TARGET_FILE_DIR:k4FWCore::k4FWCore>:$<TARGET_FILE_DIR:EDM4HEP::edm4hep>:$<TARGET_FILE_DIR:podio::podio>:$ENV{LD_LIBRARY_PATH}
    GAUDI_PLUGIN_PATH=$<TARGET_FILE_DIR:k4Gen>:$ENV{GAUDI_PLUGIN_PATH}
    PYTHONPATH=${CMAKE_BINARY_DIR}/${CMAKE_PROJECT_NAME}/genConfDir:$<TARGET_FILE_DIR:k4FWCore::k4FWCore>/../python:$ENV{PYTHONPATH}
    PATH=$<TARGET_FILE_DIR:k4FWCore::k4FWCore>/../bin:$ENV{PATH}
    K4GEN=${CMAKE_CURRENT_LIST_DIR}/data
    )
endfunction()


add_test(NAME ParticleGun
               WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
               COMMAND k4run ${CMAKE_CURRENT_LIST_DIR}/options/particleGun.py
               )
set_test_env(ParticleGun)


add_test(NAME Pythia8Default
               WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
               COMMAND  k4run ${CMAKE_CURRENT_LIST_DIR}/options/pythia.py 
              )
set_test_env(Pythia8Default)

add_test(NAME Pythia8ExtraSettings
               WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
               COMMAND  k4run ${CMAKE_CURRENT_LIST_DIR}/options/pythia.py  --pythiaExtraSettings "Beams:idA = 13" "Beams:idB = -13"
              )
set_tests_properties(Pythia8ExtraSettings PROPERTIES
  PASS_REGULAR_EXPRESSION "We collide mu- with mu"
  )
set_test_env(Pythia8ExtraSettings)

add_test(NAME MDIreader
	      WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
	      COMMAND  k4run ${CMAKE_CURRENT_LIST_DIR}/options/mdireader_test.py
	      )
set_test_env(MDIreader)

add_test(NAME Pythia8Weights
               WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
               COMMAND k4run ${CMAKE_CURRENT_LIST_DIR}/options/pythiaWeights.py
              )
set_test_env(Pythia8Weights)
set_tests_properties(Pythia8Weights PROPERTIES FIXTURES_SETUP pythia_weights_output)

add_test(NAME Pythia8WeightsCheck
               WORKING_DIRECTORY ${CMAKE_CURRENT_LIST_DIR}
               COMMAND python3 ${CMAKE_CURRENT_LIST_DIR}/tests/check_event_weights.py output_pythia_weights.root 42 Pythia8
              )
set_test_env(Pythia8WeightsCheck)
set_tests_properties(Pythia8WeightsCheck PROPERTIES FIXTURES_REQUIRED pythia_weights_output)

add_test(NAME FunctionalEventFilter
         COMMAND python3 ${CMAKE_CURRENT_LIST_DIR}/tests/run_functional_event_filter.py)
set_test_env(FunctionalEventFilter)

option(K4GEN_TEST_FILTER_DELPHES "Test generator-level filtering with the Delphes IDEA card" OFF)
if(K4GEN_TEST_FILTER_DELPHES)
  add_test(NAME FunctionalEventFilterDelphes
           COMMAND bash ${CMAKE_CURRENT_LIST_DIR}/tests/run_filter_delphes.sh)
  set_test_env(FunctionalEventFilterDelphes)
endif()

#--- Install the example options to the directory where the spack installation
#--- points the $K4GEN environment variable
install(DIRECTORY ${CMAKE_CURRENT_LIST_DIR}/options
  DESTINATION ${CMAKE_INSTALL_DATADIR}/${CMAKE_PROJECT_NAME}/examples
  PATTERN "__init__.py" EXCLUDE)

file(GLOB k4gen_config_files data/*)
install(FILES ${k4gen_config_files}
  DESTINATION ${CMAKE_INSTALL_DATADIR}/${CMAKE_PROJECT_NAME}/
  )
