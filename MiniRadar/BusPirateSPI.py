#!/usr/bin/python
import serial
import serial.tools.list_ports
import struct

class BusPirateSPI:
    USB_VID = 0x0403
    USB_PID = 0x6001
    
    BUSPIRATE_BAUD = 115200
    BUSPIRATE_MAX_RETRIES = 25
    BUSPIRATE_TIMEOUT = 5
    BUSPIRATE_SPI_CONFIG_WORD = 0x0A
    BUSPIRATE_SPI_SPEED_WORD = 0x07
    BUSPIRATE_PERIPHS_WORD = 0x0F
    BUSPIRATE_WRITEREAD_MAX_BYTES = 4096
    
    def __init__(self):
        self.serial = serial.Serial(None, self.BUSPIRATE_BAUD, timeout=0)

    def listDevices():
        devices = []

        for port in serial.tools.list_ports.grep("({0:04x}:{1:04x})|({0:04X}:{1:04X})".format(Device.USB_VID, Device.USB_PID)):
            devices.append(port[0])

        return devices     
        
    def EnterBBIOMode(self):
        self.serial.write([0x00])
        answer = self.serial.read(5)

        if (answer.decode('ascii') == "BBIO1"):
            return True
        else:
            return False
    
    def EnterSPIMode(self):
        self.serial.write([0x01])
        answer = self.serial.read(4)
        
        if (answer.decode('ascii') == "SPI1"):
            return True
        else:
            return False

    def SendCommand(self, command):
        self.serial.write([command])
        answer = self.serial.read(1)
        
        if (answer == b"\x01"):
            return True
        else:
            return False
            
    def SetSPISpeed(self, speedWord):
        return self.SendCommand(0x60 | speedWord)
        
    def SetSPIConfig(self, configWord):
        return self.SendCommand(0x80 | configWord)
        
    def SetPeriphs(self, periphWord):
        return self.SendCommand(0x40 | periphWord)

    def setSlaveSelect(self, state):
        return self.SendCommand(0x02 | (0 if (state) else 1))
    
    def readWrite(self, data):
        if (len(data) > 16):
            # This is not supported by BusPirate
            return None
        
        self.setSlaveSelect(True)
        
        self.serial.write([0x10 | (len(data)-1)])
        self.serial.write(data)
        
        if (self.serial.read(1) != b"\x01"):
            return None
        
        answer = self.serial.read(len(data))
        
        self.setSlaveSelect(False)
        
        return answer
        
    # def writeThenRead(self, data, bytesToRead):
        # bytesToWrite = len(data)

        # if (bytesToWrite > self.BUSPIRATE_WRITEREAD_MAX_BYTES):
            # return None
            
        # if (bytesToRead > self.BUSPIRATE_WRITEREAD_MAX_BYTES):
            # return None
            
        # self.setSlaveSelect(True)
        # self.serial.write([0x05])
        # self.serial.write(struct.pack(">H", bytesToWrite))
        # self.serial.write(struct.pack(">H", bytesToRead))
        # self.serial.write(data)
        
        # if (self.serial.read(1) != b"\x01"):
            # self.setSlaveSelect(False)
            # return None
        
        # response = self.serial.read(bytesToRead)
        # self.setSlaveSelect(False)
        
        # return response

    def writeThenRead(self, data, bytesToRead):
        bytesToWrite = len(data)

        if (bytesToWrite > self.BUSPIRATE_WRITEREAD_MAX_BYTES):
            return None
            
        if (bytesToRead > self.BUSPIRATE_WRITEREAD_MAX_BYTES):
            return None
            
        self.setSlaveSelect(True)
        
        self.serial.write([0x10 | (len(data)-1)])
        self.serial.write(data)
        
        if (self.serial.read(1) != b"\x01"):
            return None
        
        answer = self.serial.read(len(data))
        
        self.serial.write([0x05])
        self.serial.write(struct.pack(">H", 0))
        self.serial.write(struct.pack(">H", bytesToRead))
        
        if (self.serial.read(1) != b"\x01"):
            self.setSlaveSelect(False)
            return None
        
        response = self.serial.read(bytesToRead)
        self.setSlaveSelect(False)
        
        return response
        
    def connect(self, comport):
        errorMsg = ""
        
        self.serial.port = comport

        try:
            self.serial.open()
        except:
            pass
        
        if (not self.serial.isOpen()):
            return False, "Opening BusPirate on {} failed".format(comport)
            
        # Flush input
        self.serial.flushInput()
        self.serial.timeout = 50e-3
        
        nTries = 0
    
        while(True):
            if (self.EnterBBIOMode()):
                break
                
            if (nTries > self.BUSPIRATE_MAX_RETRIES):
                return False, "Unable to enter BusPirate BBIO mode on {}".format(comport)
                
            nTries = nTries + 1
            
        if (not self.EnterSPIMode()):
            return False, "Unable to enter BusPirate SPI mode on {}".format(comport)
            
        if (not self.SetSPIConfig(0x0A)):
            return False, "Unable to set BusPirate SPI configuration on {}".format(comport)
            
        if (not self.SetSPISpeed(0x00)):
            return False, "Unable to set BusPirate SPI speed on {}".format(comport)
            
        if (not self.SetPeriphs(0x0F)):
            return False, "Unable to set BusPirate peripheral config on {}".format(comport)
        
        self.serial.timeout = self.BUSPIRATE_TIMEOUT
        
        return True, errorMsg
        
    def disconnect(self):
        self.serial.close()
    
    def isConnected(self):
        return self.serial.isOpen()        
