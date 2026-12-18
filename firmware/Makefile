CXXFLAGS := -std=c++11 -Os -Wall -Wextra -Werror -fno-exceptions -fno-rtti
TARGET := -mmcu=atmega328p -DF_CPU=16000000UL
.PHONY: nano test
nano: build/fixture.elf
	avr-size -C --mcu=atmega328p $<
	avr-objdump -d $< > build/fixture.lst
build/fixture.elf: nano/main.cpp nano/fixture.cpp nano/fixture.hpp Makefile
	mkdir -p build
	avr-g++ $(TARGET) $(CXXFLAGS) $< nano/fixture.cpp -o $@
test: build/fixture-test
	./$<
build/fixture-test: test.cpp nano/fixture.cpp nano/fixture.hpp Makefile
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< nano/fixture.cpp -o $@
