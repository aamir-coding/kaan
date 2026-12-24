#pragma once
#include <Arduino.h>
struct FakeWire{
 uint16_t bus=24002, current=2000;
 bool missing=false;
 int reg,count;uint16_t value;
 void begin(int s,int c){assert(s==21&&c==22);}
 void setClock(int rate){assert(rate==100000);}
 void beginTransmission(uint8_t a){assert(a==0x40);count=0;}
 void write(uint8_t a){if(!count)reg=a;else if(count==1)assert(a==0x39);else assert(a==0x9b);++count;}
 int endTransmission(bool stop=true){if(stop)assert(reg==0&&count==3);return missing?1:0;}
 int requestFrom(uint8_t addr,size_t n){assert(addr==0x40&&n==2);value=reg==1?current:bus;count=0;return 2;}
 int read(){return count++?value&255:value>>8;}
} Wire;
