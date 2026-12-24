#pragma once
#include <stdint.h>
#include <cstdio>
#include <cassert>
uint32_t elapsed = 0;
uint32_t millis(){return elapsed;}
void delay(uint32_t x){elapsed+=x;}
struct FakeSerial{
 void begin(int b){assert(b==115200);}
 void println(const char* s){puts(s);}
 template<typename... A> void printf(const char* s,A... a){std::printf(s,a...);}
} Serial;
