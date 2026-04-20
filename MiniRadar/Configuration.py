#!/usr/bin/python

import numpy as np
import collections
import math
import struct
from . import Device

class Configuration:
    def __init__(self, devicePreset):
        self.devicePreset = devicePreset

        # Load some initial values
        self.setupSweepRepeat(1, 1E-3)
        self.setIFGain(0)
        self.setCPWord(self.devicePreset.MAINCPVAL)
        self.setSweepMode('SINGLE')

    def setupSweep(self, startFreq, stopFreq, sweepDuration):
        if ( (stopFreq < self.devicePreset.FMIN) or (startFreq > self.devicePreset.FMAX) ):
            return False

        # Determine ramp slope
        if (stopFreq > startFreq):
            # Rising slope ramp
            self.sweepSlope = 'UP'
        else:
            # Falling slope ramp
            self.sweepSlope = 'DOWN'

        # calculate auxiliary PLL values
        self.auxPFDFreq = self.devicePreset.FREF / self.devicePreset.AUXREFDIV
        self.auxDiv = int(round(self.devicePreset.FAUX / self.devicePreset.AUXRFDIV / self.auxPFDFreq))
        # Update with rounded values
        self.auxVCOFreq = self.auxDiv * self.auxPFDFreq * self.devicePreset.AUXRFDIV

        # calculate sweep PLL parameter
        sweepBandwidth = startFreq - stopFreq
        self.mainPFDFreq = self.devicePreset.FREF / self.devicePreset.MAINREFDIV
        self.mainDiv = (self.auxVCOFreq - (startFreq / self.devicePreset.MAINRFMUL / self.devicePreset.MAINRFDIV)) / self.devicePreset.MAINRFNPRE / self.mainPFDFreq
        self.mainDivInt = int(math.floor(self.mainDiv))
        self.mainDivFrac = int(round(((self.mainDiv - self.mainDivInt) * (2**self.devicePreset.DSMBITS))))
        self.sweepStepCount = int(round((sweepDuration * self.mainPFDFreq)))
        self.sweepStepSize = int(round(((sweepBandwidth / self.devicePreset.MAINRFMUL / self.devicePreset.MAINRFDIV / self.devicePreset.MAINRFNPRE) * (2**self.devicePreset.DSMBITS) / (self.sweepStepCount * self.mainPFDFreq))))

        # update rounded values
        self.sweepDuration = self.sweepStepCount / self.mainPFDFreq
        self.sweepPLLFreq = self.mainPFDFreq * (self.mainDivInt + self.mainDivFrac / (2**self.devicePreset.DSMBITS))
        self.sweepStartFreq = (self.auxVCOFreq - self.sweepPLLFreq * self.devicePreset.MAINRFNPRE) * self.devicePreset.MAINRFDIV * self.devicePreset.MAINRFMUL
        self.sweepFreqStep = self.sweepStepSize * self.mainPFDFreq / (2**self.devicePreset.DSMBITS) * self.devicePreset.MAINRFNPRE * self.devicePreset.MAINRFDIV * self.devicePreset.MAINRFMUL
        self.sweepStopFreq = self.sweepStartFreq - (self.sweepStepCount * self.sweepFreqStep)
        self.ifSampleFreq = self.devicePreset.FSAMPLE
        self.ifSampleCount = int(round((self.sweepDuration * self.devicePreset.FSAMPLE)))

        self.sweepBandwidth = self.sweepStartFreq - self.sweepStopFreq
        self.sweepCenterFreq = (self.sweepStartFreq + self.sweepStopFreq) / 2
        self.sweepGradient = self.sweepBandwidth / self.sweepDuration

        return True

    def setupSweepRepeat(self, sweepCount, sweepWaitTime):
        if (sweepCount == 0):
            # Unlimited sweeps
            self.sweepCount = 0
            self.sweepWaitTime = round(sweepWaitTime * 1E6)
            return True;
        elif (sweepCount == 1):
            # Single sweep. Don't set sweep time
            self.sweepCount = sweepCount
        else:
            if (sweepWaitTime is None):
                return False;

            self.sweepWaitTime = round(sweepWaitTime * 1E6) # sweepWaitTime in Microseconds
            self.sweepCount = sweepCount

        return True

    def setDownsampleMode(self, downsampling):
        if (downsampling in Device.POSTPROCESS_DOWNSAMPLING_MODES.keys()):
            self.ifDownsampling = downsampling
            self.ifSampleFreq = self.devicePreset.FSAMPLE/self.ifDownsampling
            return True
        else:
            return False

    def setIFGain(self, decibels):
        self.ifGain = decibels
        return True

    def setCPWord(self, word):
        # HMC701
        self.cpword = "{:x}".format((word << 5) | word)
        return True

    def setSweepMode(self, sweepMode):
        if (sweepMode == 'ALTERNATING' or sweepMode == 'SINGLE'):
            self.sweepMode = sweepMode
            return True
        else:
            # Illegal or unsupported rampmode
            return False

    def initDevice(self, deviceHandle):
        # Write data to radar
        deviceHandle.cmdInit()
        deviceHandle.cmdAuxRDiv(self.devicePreset.AUXREFDIV)
        deviceHandle.cmdMainRDiv(self.devicePreset.MAINREFDIV)

        if hasattr(self, 'auxDiv'): deviceHandle.cmdAuxNDiv(self.auxDiv)
        if hasattr(self, 'mainDivInt'): deviceHandle.cmdMainNDivInt(self.mainDivInt)
        if hasattr(self, 'mainDivFrac'): deviceHandle.cmdMainNDivFrac(self.mainDivFrac)
        if hasattr(self, 'sweepStepCount'): deviceHandle.cmdSweepStepCount(self.sweepStepCount)
        if hasattr(self, 'sweepStepSize'): deviceHandle.cmdSweepStepSize( abs(self.sweepStepSize) )
        if hasattr(self, 'ifSampleCount'): deviceHandle.cmdSampleCount(self.ifSampleCount)
        if hasattr(self, 'sweepCount'): deviceHandle.cmdSweepCount(self.sweepCount)
        if hasattr(self, 'sweepWaitTime'): deviceHandle.cmdSweepWaitTime(self.sweepWaitTime)
        if hasattr(self, 'ifGain'): deviceHandle.cmdIFGain(self.ifGain)
        if hasattr(self, 'cpword'): deviceHandle.cmdCPWord(self.cpword)

        if hasattr(self, 'sweepSlope'): deviceHandle.cmdSweepSlope(self.sweepSlope)
        if hasattr(self, 'sweepMode'): deviceHandle.cmdSweepMode(self.sweepMode)
        if hasattr(self, 'ifDownsampling'): deviceHandle.cmdPostProcess(deviceHandle.POSTPROCESS_DOWNSAMPLING_MODES[self.ifDownsampling])

    def readIfData(self, deviceHandle, singleSweep=False):
        # Determine number of sweeps to gather data for
        if hasattr(self, 'sweepCount') and not singleSweep:
            sweepCount = self.sweepCount
        else:
            sweepCount = 1

        if hasattr(self, 'ifDownsampling'):
           ifDownsampling = self.ifDownsampling
        else:
           ifDownsampling = 1

        sampleCount = int(self.ifSampleCount/ifDownsampling)
        ifData = []
        sampleCountTotal = sampleCount * sweepCount
        bytesTotal = sampleCountTotal * self.devicePreset.RESBITS / 8
        structFormat = "<{}h".format(sampleCount * sweepCount)

        # Acquire data, unpack and rearrange into list of lists
        if (deviceHandle.lastResult['statusCode'] == deviceHandle.STATUS_CODE_OK_WITH_DATA):
            rawData = deviceHandle.readBinaryData(bytesTotal)
            ifData = struct.unpack(structFormat, rawData)
        elif (deviceHandle.lastResult['statusCode'] == deviceHandle.STATUS_CODE_OK_WITH_COMPRESSED_DATA):
            dataLen = struct.unpack("<h", deviceHandle.readBinaryData(2))[0]
            rawData = deviceHandle.readBinaryData(dataLen)
            ifData = self.uncompressData(rawData)
        else:
            return None

        assert bytesTotal == self.devicePreset.RESBITS / 8 * len(ifData)
        
        return [ifData[i:i+sampleCount] for i in range(0, len(ifData), sampleCount)]

    def readIfDataNumpy(self, deviceHandle, singleSweep=False) -> np.ndarray:
        # Determine number of sweeps to gather data for
        if hasattr(self, 'sweepCount') and not singleSweep:
            sweepCount = self.sweepCount
        else:
            sweepCount = 1

        if hasattr(self, 'ifDownsampling'):
            ifDownsampling = self.ifDownsampling
        else:
            ifDownsampling = 1

        sampleCount = int(self.ifSampleCount/ifDownsampling)
        sampleCountTotal = sampleCount * sweepCount
        bytesTotal = sampleCountTotal * self.devicePreset.RESBITS / 8
        structFormat = "<{}h".format(sampleCount * sweepCount)
        ifData = np.zeros((sampleCount,sweepCount))

        # Acquire data, unpack and rearrange into list of lists
        if (deviceHandle.lastResult['statusCode'] == deviceHandle.STATUS_CODE_OK_WITH_DATA):
            rawData = deviceHandle.readBinaryData(bytesTotal)
            ifData = struct.unpack(structFormat, rawData)
        elif (deviceHandle.lastResult['statusCode'] == deviceHandle.STATUS_CODE_OK_WITH_COMPRESSED_DATA):
            dataLen = struct.unpack("<h", deviceHandle.readBinaryData(2))[0]
            rawData = deviceHandle.readBinaryData(dataLen)
            ifData = self.uncompressData(rawData)
        else:
            return None

        assert bytesTotal == self.devicePreset.RESBITS / 8 * len(ifData)

        # create numpy array with ifData stored inside
        out = np.zeros(shape=(sampleCount,sweepCount))
        for col in np.arange(stop=sweepCount):
            out[:,col] = ifData[(col*sampleCount):((col+1)*sampleCount)]

        #return [ifData[i:i+sampleCount] for i in range(0, len(ifData), sampleCount)]
        return out

    def uncompressData(self, compressedData):
        from collections import deque
        queue = deque(compressedData)
        ifData = []
        previousValue = 0

        while (len(queue) > 0):
            dataByte = queue.popleft()
            if (dataByte == 0x80):
                # Pop two bytes and convert to int16_t
                dataWord = [queue.popleft(), queue.popleft()]
                Value = struct.unpack("<h", bytes(dataWord))[0]
            else:
                # Use previous value and reverse delta encoding
                diff = struct.unpack("<b", bytes([dataByte]))[0]
                Value = previousValue + diff
                
            ifData += [Value]
            previousValue = Value
        return ifData

    def __str__(self):
        result = ""

        for var, value in vars(self).items():
            result = result + '{:>20}: {}\n'.format(var, value)

        return result

