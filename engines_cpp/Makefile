CXX ?= g++
CXXFLAGS=-std=c++20 -O3 -Wall -Wextra -Wpedantic
LIB=build/libbrain_kernel.so
ifeq ($(OS),Windows_NT)
LIB=build/brain_kernel.dll
endif
all: $(LIB)
$(LIB): kernel.cpp brain_kernel.h
	mkdir -p build
	$(CXX) $(CXXFLAGS) -shared -fPIC kernel.cpp -lgmpxx -lgmp -o $@
test: $(LIB)
	$(CXX) $(CXXFLAGS) test.cpp $(LIB) -o build/check
	./build/check
