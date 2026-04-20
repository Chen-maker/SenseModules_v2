#!/usr/bin/python
# Bus Pirate Version (SPI)

import serial
import serial.tools.list_ports
import sys
import datetime
import time
import struct
from .MINIRADARSERIALDEFS import *
from .BusPirateSPI import *

class DeviceBP: 
    def __init__(self, verboseFunc = None):
        self.verboseFunc = verboseFunc
        self.busPirate = BusPirateSPI()
        
    def verboseLog(self, text):
        if (self.verboseFunc):
            self.verboseFunc(text)
                
    def listDevices():
        return BusPirateSPI.listDevices()
    
    def registerReverseLookup(regIdx):
        varDict = globals()
        
        for varName in varDict:
            if (varName.startswith('MR_REG_') and varDict[varName] == regIdx):
                return varName.split('MR_REG_',1)[-1] # Strip MR_REG_ from string
        
        return None
        
    def execSerialCmd(self, command, idx, data = None):
        txData = [command, 0x00, 0x00, 0x00]
        txData[0] |= (idx << MR_COMMAND_REGISTER_POS) & MR_COMMAND_REGISTER_MASK
        
        if (data is not None):
            txData[1:4] = list(bytearray(struct.pack('>L', data)))[1:4]
        
        rxData = self.busPirate.readWrite(txData)
        rxData = bytearray(rxData)
        rxData[0] = 0x00 # delete statusbyte
        rxData = struct.unpack('>L', rxData)[0]
        return rxData
    
    def readWriteRegister(self, regIdx, regData = None):
        if (regData is not None):
            self.verboseLog("Write Reg {}<0x{:02X}>:<0x{:06X}>".format(DeviceBP.registerReverseLookup(regIdx), regIdx, regData))
            return self.execSerialCmd(MR_OPCODE_WRITE, regIdx, regData)
        else:
            rxData = self.execSerialCmd(MR_OPCODE_READ, regIdx, regData)
            self.verboseLog("Read Reg  {}<0x{:02X}>:<0x{:06X}>".format(DeviceBP.registerReverseLookup(regIdx), regIdx, rxData))
            return rxData
    
    def setRegisterMask(self, regIdx, regMask):
        self.verboseLog("Set Reg   {}<0x{:02X}>:<0x{:06X}>".format(DeviceBP.registerReverseLookup(regIdx), regIdx, regMask))
        return self.execSerialCmd(MR_OPCODE_MASK_SET, regIdx, regMask)
        
    def clrRegisterMask(self, regIdx, regMask):
        self.verboseLog("Clr Reg   {}<0x{:02X}>:<0x{:06X}>".format(DeviceBP.registerReverseLookup(regIdx), regIdx, regMask))
        return self.execSerialCmd(MR_OPCODE_MASK_CLR, regIdx, regMask)
        
    def readStatusByte(self):
        statusByte = self.busPirate.readWrite([MR_OPCODE_NOP])
        return struct.unpack('B', statusByte)[0]
        
    def connect(self, comport):
        isSuccess, errorMsg = self.busPirate.connect(comport)

        if (isSuccess):
            self.verboseLog("Connection to BusPirate on {} succeeded".format(comport))
        else:
            self.verboseLog(errorMsg)
            

        # Try to retrieve version information
        # result = self.getSetCmd(self.COMMAND_VERSION)

        # if (result is not None):
            # if (result['statusCode'] == self.STATUS_CODE_OK_WITH_TEXT):
                # self.versionString = result['response']
            # else:
                # return False
        # else:
            # return False
        
        return isSuccess
    
    def disconnect(self):
        # Switch off external trigger
        self.clrRegisterMask(MR_REG_CTRL_STATUS, MR_CTRL_STATUS_EXTTRIG_MASK);
        
        self.verboseLog("Closing serial port")
        self.busPirate.disconnect()
    
    def isConnected(self):
        return self.busPirate.isConnected()

    def readBinaryData(self, bytesToRead):
        self.verboseLog("Reading {} bytes of binary data".format(int(bytesToRead)))
        index = 0
        rxData = b''
        bytesToRead = int(bytesToRead)
        
        while (index < bytesToRead):
            self.verboseLog("Waiting for data to be available")    
            # There is still data we need to get from radar
            # Wait for actual data to be available
            while not (self.readStatusByte() & MR_STATUSBYTE_DATA_AVAIL_MASK):
                pass
            
            # Readout the number bytes available in radar
            bytesAvailable = self.readWriteRegister(MR_REG_DATA_CTRL_STATUS) & MR_DATA_CTRL_STATUS_BYTES_AVAIL_MASK
            
            while bytesAvailable > 0:
                # Determine amount of bytes to read in this call
                bytesThisTime = min(bytesAvailable, BusPirateSPI.BUSPIRATE_WRITEREAD_MAX_BYTES)
                self.verboseLog("Reading block of {} bytes".format(bytesThisTime))
                # Convert current startIdx
                startIdx = list(bytearray(struct.pack(">L", index)))
                txData = [MR_OPCODE_READ_DATA] + startIdx[1:4]
                # read data block at idx
                rxData = rxData + self.busPirate.writeThenRead(txData, bytesThisTime)
                # update vars
                bytesAvailable = bytesAvailable - bytesThisTime
                index = index + bytesThisTime
            
        return rxData
    
# Commands    
    def cmdVersion(self):
        return None

    def cmdInit(self):
        return self.setRegisterMask(MR_REG_CTRL_STATUS, MR_CTRL_STATUS_EXTTRIG_MASK | MR_CTRL_STATUS_CLEAR_DATA_MASK)        
        
    def cmdAuxRDiv(self, newAuxRDiv = None):
        return self.readWriteRegister(MR_REG_AUX_RDIV, newAuxRDiv)
        
    def cmdAuxNDiv(self, newAuxNDiv = None):
        return self.readWriteRegister(MR_REG_AUX_NDIV, newAuxNDiv)
    
    def cmdMainRDiv(self, newMainRDiv = None):
        return self.readWriteRegister(MR_REG_MAIN_RDIV, newMainRDiv)
     
    def cmdMainNDivInt(self, newMainNDivInt = None):
        return self.readWriteRegister(MR_REG_MAIN_NDIV_INT, newMainNDivInt)
        
    def cmdMainNDivFrac(self, newMainNDivFrac = None):
        return self.readWriteRegister(MR_REG_MAIN_NDIV_FRAC, newMainNDivFrac)
    
    def cmdSweepStepCount(self, newStepCount = None):
        return self.readWriteRegister(MR_REG_SWEEP_STEPCOUNT, newStepCount)
    
    def cmdSweepStepSize(self, newStepSize = None):
        return self.readWriteRegister(MR_REG_SWEEP_STEPSIZE, newStepSize)
    
    def cmdSweepCount(self, newSweepCount = None):
        return self.readWriteRegister(MR_REG_SWEEP_RAMPCOUNT, newSweepCount)
        
    def cmdSweepWaitTime(self, newWaitTime = None):
        return self.readWriteRegister(MR_REG_SWEEP_RAMPWAIT, newWaitTime)
        
    def cmdSampleCount(self, newSampleCount = None):
        return self.readWriteRegister(MR_REG_SWEEP_SAMPLECOUNT, newSampleCount)
  
    def cmdIFGain(self, newIFGain = None):
        return self.readWriteRegister(MR_REG_IFGAIN, newIFGain)
        
    def cmdStartSweep(self):

        self.busPirate.setSlaveSelect(True)
        self.busPirate.setSlaveSelect(False)
        
        # Trigger
        #self.setRegisterMask(MR_REG_CTRL_STATUS, MR_CTRL_STATUS_SOFT_START_MASK)
       
        #statusbyte = self.readStatusByte()
        # Check whether radar was busy already
        #if (not (statusbyte & MR_STATUSBYTE_BUSY_MASK)):
        #    return True
        #else:
        #    self.verboseLog("Start did not succeed. Radar is busy ({})".format(statusbyte))
        #    return False
        return True

    def cmdSweepSlope(self, newSweepSlope = None):
        if (newSweepSlope == "UP"):
            return self.setRegisterMask(MR_REG_CTRL_STATUS, MR_CTRL_STATUS_RAMP_SLOPE_MASK)
        elif (newSweepSlope == "DOWN"):
            return self.clrRegisterMask(MR_REG_CTRL_STATUS, MR_CTRL_STATUS_RAMP_SLOPE_MASK)
        else:
            return True if self.readWriteRegister(MR_REG_CTRL_STATUS) & MR_CTRL_STATUS_RAMP_SLOPE_MASK else False


    
