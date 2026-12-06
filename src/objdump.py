import struct, sys
r=open(sys.argv[1],'rb').read()
h=lambda a: struct.unpack('<H',r[a-0x8C000000:a-0x8C000000+2])[0]
b=lambda a: r[a-0x8C000000]
for n in range(64):
    o=0x8CE6B4C0+0x680*n
    if b(o): print(n,'k',h(o+8),'sub',h(o+6),'b4',b(o+4),'38E',h(o+0x38E),'392',h(o+0x392),'214',b(o+0x214),'390',h(o+0x390),'x',h(o+0x66),'y',h(o+0x6A),'96',h(o+0x96),'208',h(o+0x208),'234',hex(h(o+0x234)),'24A',hex(h(o+0x24A)),'24',h(o+0x24))
