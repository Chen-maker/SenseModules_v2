#!/usr/bin/python

import serial
import serial.tools.list_ports
import sys
import datetime
import time

class Device: 
    COMMAND_VERSION = "VERSION"
    COMMAND_INIT = "INIT"
    COMMAND_MAINPLLLOCK = "MAINPLLLOCK"
    COMMAND_AUXPLLLOCK = "AUXPLLLOCK"
    COMMAND_MAINPLLREAD = "MAINPLLREAD"
    COMMAND_MAINPLLWRITE = "MAINPLLWRITE"
    COMMAND_AUXPLLREAD = "AUXPLLREAD"
    COMMAND_AUXPLLWRITE = "AUXPLLWRITE"
    COMMAND_MAIN_NDIV_INT = "NDIV"
    COMMAND_MAIN_NDIV_FRAC = "NDIV_FRAC"
    COMMAND_AUX_NDIV = "NDIV_AUX"
    COMMAND_MAIN_RDIV = "RDIV"
    COMMAND_AUX_RDIV = "RDIV_AUX"
    COMMAND_SWEEP_STEPCOUNT = "STEPCOUNT"
    COMMAND_SWEEP_STEPSIZE = "STEPSIZE"
    COMMAND_SWEEP_COUNT = "RAMPCOUNT"
    COMMAND_SWEEP_WAIT = "RAMPWAIT"
    COMMAND_SWEEP_START = "STARTRAMP"
    COMMAND_SWEEP_STOP = "STOPRAMP"
    COMMAND_IFGAIN = "IFGAIN"
    COMMAND_CPWORD = "CPWORD"
    COMMAND_SAMPLECOUNT = "SAMPLECOUNT"
    COMMAND_POWER_SAVE = "POWER_SAVE"
    COMMAND_POWER_FAULT = "POWER_FAULT"
    COMMAND_SWEEP_SLOPE = "RAMPSLOPE"
    COMMAND_SWEEP_MODE = "RAMPMODE"
    COMMAND_POSTPROCESS = "POSTPROCESS"

    STATUS_CODE_OK = 100
    STATUS_CODE_OK_WITH_TEXT = 101
    STATUS_CODE_OK_WITH_DATA = 102
    STATUS_CODE_OK_WITH_COMPRESSED_DATA = 103
    STATUS_CODE_FALSE = 110
    STATUS_CODE_TRUE = 111
    STATUS_CODE_UNKNOWN_COMMAND = 200
    STATUS_CODE_UNKNOWN_COMMAND_USAGE = 201
    STATUS_CODE_INVALID_PARAMETER = 202
    STATUS_CODE_INVALID_BUSY = 202
    STATUS_CODE_INTERNAL_ERROR = 250

    STATUS_CODES_SUCCESS = [
        STATUS_CODE_OK,
        STATUS_CODE_OK_WITH_TEXT,
        STATUS_CODE_OK_WITH_DATA,
        STATUS_CODE_OK_WITH_COMPRESSED_DATA,
        STATUS_CODE_FALSE,
        STATUS_CODE_TRUE
    ]

    STATUS_CODES_FAILURE = [
        STATUS_CODE_UNKNOWN_COMMAND,
        STATUS_CODE_UNKNOWN_COMMAND_USAGE,
        STATUS_CODE_INVALID_PARAMETER,
        STATUS_CODE_INVALID_BUSY,
        STATUS_CODE_INTERNAL_ERROR
    ]

    POSTPROCESS_DOWNSAMPLING_MODES = {
        1: 'OFF',
        2: 'DOWNSAMPLE2X',
        4: 'DOWNSAMPLE4X'
    }

    LINE_ENDING = "\r"
    SUGGEST_CHAR = "?"
    SET_CHAR = "="
    GET_CHAR = "?"

    USB_VID = 0x0483
    USB_PID = 0x5740

    lastStatusCode = None

    def __init__(self, verboseFunc = None):
        self.verboseFunc = verboseFunc
        self.serial = serial.Serial(None, 9600, timeout=20.0)
        self.versionString = ""

    def verboseLog(self, text):
        if (self.verboseFunc):
            self.verboseFunc(text)

    def listDevices():
        devices = []

        for port in serial.tools.list_ports.grep("({0:04x}:{1:04x})|({0:04X}:{1:04X})".format(Device.USB_VID, Device.USB_PID)):
            devices.append(port[0])

        return devices

    def connect(self, comport):

        self.serial.port = comport
        try:
            self.serial.open()
        except:
            pass

        if (self.serial.isOpen()):
            # Send escape key to force clearing the input buffer
            self.serial.write(b"\x1B")
            self.verboseLog("Opening serial port {} succeeded".format(comport))
            self.serial.flushInput()
        else:
            self.verboseLog("Opening serial port {} failed".format(comport))
            return False

        # Try to retrieve version information
        result = self.getSetCmd(self.COMMAND_VERSION)

        if (result is not None):
            if (result['statusCode'] == self.STATUS_CODE_OK_WITH_TEXT):
                self.versionString = result['response']
            else:
                return False
        else:
            return False

        return True

    def disconnect(self):
        self.verboseLog("Closing serial port")
        self.serial.close()

    def isConnected(self):
        return self.serial.isOpen()

    def readBinaryData(self, bytesToRead):
        self.verboseLog("Reading {} bytes of binary data".format(int(bytesToRead)))
        return self.serial.read(int(bytesToRead))

    def writeCmd(self, cmd):
        # Execute command
        cmdLine = cmd + self.LINE_ENDING
        self.serial.write(cmdLine.encode('ascii'))

        # Get status response
        try:
            line = self.serial.readline()
            status = line.decode('ascii').strip()
        except Exception as e:
            self.verboseLog("Executing <{}>: {} [{}]".format(cmd, e, line))
            return None

        if (len(status) == 0):
            self.verboseLog("Executing <{}>: Timeout".format(cmd))
            return None
        else:
            self.verboseLog("Executing <{}>: {}".format(cmd, status))

        statusCode, statusText = status.split(":")
        statusCode = int(statusCode)

        result = {'statusCode': statusCode, 'statusText': statusText, 'response': None}
        self.lastResult = result

        if (statusCode == self.STATUS_CODE_OK_WITH_TEXT):
            result['response'] =  self.readResponse()
        elif (statusCode == self.STATUS_CODE_TRUE):
            result['response'] = True
        elif (statusCode == self.STATUS_CODE_FALSE):
            result['response'] = False

        return result

    def readResponse(self):
        # Read response to command, if any
        response = self.serial.readline().decode('ascii').rstrip()
        self.verboseLog("Response: {}".format(response))
        return response

    def execCmd(self, cmd, args=None):
        if (args is None):
            return self.writeCmd("{}".format(cmd))
        else:
            return self.writeCmd("{} {}".format(cmd, args))

    def getSetCmd(self, cmd, arg=None):
        # Determine if set or get mode
        if (arg is None):
            return self.writeCmd("{}{}".format(cmd, self.GET_CHAR))
        else:
            return self.writeCmd("{}{}{}".format(cmd, self.SET_CHAR, arg))

    def getCmdSuggestions(self, cmd):
        result = self.getSetCmd(cmd, self.SUGGEST_CHAR)
        if (result['response'] is not None):
            result['suggestions'] = result['response'].split(",")

        return result

    def cmdVersion(self):
        return self.getSetCmd(self.COMMAND_VERSION)

    def cmdInit(self):
        return self.execCmd(self.COMMAND_INIT)

    def cmdAuxRDiv(self, newAuxRDiv = None):
        return self.getSetCmd(self.COMMAND_AUX_RDIV, newAuxRDiv)

    def cmdAuxNDiv(self, newAuxNDiv = None):
        return self.getSetCmd(self.COMMAND_AUX_NDIV, newAuxNDiv)

    def cmdMainRDiv(self, newMainRDiv = None):
        return self.getSetCmd(self.COMMAND_MAIN_RDIV, newMainRDiv)

    def cmdMainNDivInt(self, newMainNDivInt = None):
        return self.getSetCmd(self.COMMAND_MAIN_NDIV_INT, newMainNDivInt)

    def cmdMainNDivFrac(self, newMainNDivFrac = None):
        return self.getSetCmd(self.COMMAND_MAIN_NDIV_FRAC, newMainNDivFrac)

    def cmdSweepStepCount(self, newStepCount = None):
        return self.getSetCmd(self.COMMAND_SWEEP_STEPCOUNT, newStepCount)

    def cmdSweepStepSize(self, newStepSize = None):
        return self.getSetCmd(self.COMMAND_SWEEP_STEPSIZE, newStepSize)    

    def cmdSweepCount(self, newSweepCount = None):
        return self.getSetCmd(self.COMMAND_SWEEP_COUNT, newSweepCount)    

    def cmdSweepWaitTime(self, newWaitTime = None):
        return self.getSetCmd(self.COMMAND_SWEEP_WAIT, newWaitTime)     

    def cmdSampleCount(self, newSampleCount = None):
        return self.getSetCmd(self.COMMAND_SAMPLECOUNT, newSampleCount)       

    def cmdIFGain(self, newIFGain = None):
        return self.getSetCmd(self.COMMAND_IFGAIN, newIFGain)

    def cmdCPWord(self, newWord = None):
        return self.getSetCmd(self.COMMAND_CPWORD, newWord)

    def cmdSweepSlope(self, newSweepSlope = None):
        return self.getSetCmd(self.COMMAND_SWEEP_SLOPE, newSweepSlope)

    def cmdSweepMode(self, newSweepMode = None):
        return self.getSetCmd(self.COMMAND_SWEEP_MODE, newSweepMode)

    def cmdStartSweep(self):
        return self.execCmd(self.COMMAND_SWEEP_START)

    def cmdPostProcess(self, newPostProcMode = None):
        return self.getSetCmd(self.COMMAND_POSTPROCESS, newPostProcMode)
