CXX      ?= c++
CXXFLAGS ?= -std=c++17 -O2
WARNINGS := -Wall -Wextra -Wpedantic -Wconversion -Werror
PYTHON   ?= python3

.PHONY: test clean

test: tests/test_codec
	./tests/test_codec
	$(PYTHON) verify/verify.py --check

tests/test_codec: tests/test_codec.cpp include/closing_time_codec.hpp
	$(CXX) $(CXXFLAGS) $(WARNINGS) -Iinclude -o $@ $<

clean:
	rm -f tests/test_codec
