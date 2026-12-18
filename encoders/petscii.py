import unicodedata
import re
from itertools import groupby
from common.classes import Encoder
from common.imgcvt import gfxmodes, GFX_MODES
import os
import codecs
from copy import deepcopy

# PETSCII constants

#--Control codes
STOP = 0x03
DISABLE_CBMSHIFT = 0x08
ENABLE_CBMSHIFT = 0x09
RETURN = 0x0D
TOLOWER = 0x0E
RVS_ON = 0x12
RUN = 0x83
SH_RETURN = 0x8D
TOUPPER = 0x8E
RVS_OFF = 0x92
#--Plus/4
FLASH_ON = 0x82
FLASH_OFF = 0x84
ESC = 0x1B

#--Special chars
POUND = 0x5C
LEFT_ARROW = 0x5F
PI = 0x7E

#--Editor
CRSR_LEFT = 0x9D
CRSR_RIGHT = 0x1D
CRSR_UP = 0x91
CRSR_DOWN = 0x11
CLEAR = 0x93
INSERT = 0x94
HOME = 0x13
DELETE = 0x14

#--Colors
BLACK    = 0x90
WHITE    = 0x05
RED      = 0x1C
CYAN     = 0x9F
PURPLE   = 0x9C
GREEN    = 0x1E
BLUE     = 0x1F
YELLOW   = 0x9E
ORANGE   = 0x81
BROWN    = 0x95
PINK     = 0x96
GREY1    = 0x97
GREY2    = 0x98
LT_GREEN = 0x99
LT_BLUE  = 0x9A
GREY3    = 0x9B
#--C128
DK_CYAN   = 0x97
DK_PURPLE = 0x81

#--F Keys
F1 = 0x85
F3 = 0x86
F5 = 0x87
F7 = 0x88
F2 = 0x89
F4 = 0x8A
F6 = 0x8B
F8 = 0x8C
#--Plus/4
HELP = 0x8C


#--GFX
HLINE = 0x60
CROSS = 0x7B
VLINE = 0x7D
LEFT_HASH = 0x7C
HASH = 0xA6
BOTTOM_HASH = 0xA8
COMM_B = 0xBF
COMM_U = 0xB8
COMM_O = 0xB9
COMM_J = 0xB5
COMM_L = 0xB6
CHECKMARK = 0xBA
UL_CORNER = 0xB0     # Box corners
UR_CORNER = 0xAE
LL_CORNER = 0xAD
LR_CORNER = 0xBD
V_RIGHT = 0xAB       # Box borders
V_LEFT  = 0xB3
H_UP    = 0xB1
H_DOWN  = 0xB2
UL_QUAD = 0xBE       # Semigraphics
UR_QUAD = 0xBC
LL_QUAD = 0xBB
LR_QUAD = 0xAC
L_HALF  = 0xA1
B_HALF  = 0xA2
UL_LR_QUAD = COMM_B
L_NARROW = 0xB5
R_NARROW = 0xB6
U_NARROW = 0xB8
B_NARROW = 0xB9

#-- Chars used by the BBS
SPINNER = COMM_B    # Character to use while waiting
BACK = LEFT_ARROW

# Color code to palette index dictionary
PALETTE = {chr(BLACK):0,chr(WHITE):1,chr(RED):2,chr(CYAN):3,chr(PURPLE):4,chr(GREEN):5,chr(BLUE):6,chr(YELLOW):7,
           chr(ORANGE):8,chr(BROWN):9,chr(PINK):10,chr(GREY1):11,chr(GREY2):12,chr(LT_GREEN):13,chr(LT_BLUE):14,chr(GREY3):15}
PALETTE264 = {chr(BLACK):0x00,chr(WHITE):0x71,chr(RED):0x32,chr(CYAN):0x63,chr(PURPLE):0x34,chr(GREEN):0x45,chr(BLUE):0x26,chr(YELLOW):0x67,
              chr(ORANGE):0x48,chr(BROWN):0x29,chr(PINK):0x52,chr(GREY1):0x31,chr(GREY2):0x41,chr(LT_GREEN):0x65,chr(LT_BLUE):0x46,chr(GREY3):0x51}
PALETTE20 = {chr(BLACK):0,chr(WHITE):1,chr(RED):2,chr(CYAN):3,chr(PURPLE):4,chr(GREEN):5,chr(BLUE):6,chr(YELLOW):7}

PALETTE128 ={chr(BLACK):0,chr(GREY2):1,chr(BLUE):2,chr(LT_BLUE):3,chr(GREEN):4,chr(LT_GREEN):5,chr(DK_CYAN):6,chr(CYAN):7,
             chr(RED):8,chr(PINK):9,chr(DK_PURPLE):10,chr(PURPLE):11,chr(BROWN):12,chr(YELLOW):13,chr(GREY3):14,chr(WHITE):15}

#--Non printable characters grouped
NONPRINTABLE = [chr(i) for i in range(0,13)]+[chr(i) for i in range(14,32)]+[chr(i) for i in range(128,160)]

##############
# TML tags
##############
t_mono = 	{'PET64':{'CLR':chr(CLEAR),'HOME':chr(HOME),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),'BR':'\r',
            'CBMSHIFT-D':chr(DISABLE_CBMSHIFT),'CBMSHIFT-E':chr(ENABLE_CBMSHIFT),'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER),
            'BLACK':chr(BLACK),'WHITE':chr(WHITE),'RED':chr(RED),'CYAN':chr(CYAN),'PURPLE':chr(PURPLE),'GREEN':chr(GREEN),'BLUE':chr(BLUE),'YELLOW':chr(YELLOW),
            'ORANGE':chr(ORANGE),'BROWN':chr(BROWN),'PINK':chr(PINK),'GREY1':chr(GREY1),'GREY2':chr(GREY2),'LTGREEN':chr(LT_GREEN),'LTBLUE':chr(LT_BLUE),'GREY3':chr(GREY3),
            'LTGREY':chr(GREY3),'MGREY':chr(GREY2),'GREY':chr(GREY2),'DGREY':chr(GREY1),
            'SPINNER':(lambda conn:conn.SetHold(),[('conn','_C')]),'BACK':chr(BACK)},
            
            'PET264':{'FLASHON':chr(FLASH_ON),'FLASHOFF':chr(FLASH_OFF)},
            
            'PET20':{'CLR':chr(CLEAR),'HOME':chr(HOME),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),'BR':'\r','UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER),
            'SPINNER':(lambda conn:conn.SetHold(),[('conn','_C')]),'BACK':chr(BACK),
            'BLACK':chr(BLACK),'WHITE':chr(WHITE),'RED':chr(RED),'CYAN':chr(CYAN),'PURPLE':chr(PURPLE),'GREEN':chr(GREEN),'BLUE':chr(BLUE),'YELLOW':chr(YELLOW)},
            
            'PET128':{'CLR':chr(CLEAR),'HOME':chr(HOME),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),'BR':'\r',
            'CBMSHIFT-D':chr(DISABLE_CBMSHIFT),'CBMSHIFT-E':chr(ENABLE_CBMSHIFT),'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER),
            'BLACK':chr(BLACK),'WHITE':chr(WHITE),'RED':chr(RED),'CYAN':chr(CYAN),'PURPLE':chr(PURPLE),'GREEN':chr(GREEN),'BLUE':chr(BLUE),'YELLOW':chr(YELLOW),
            'DPURPLE':chr(DK_PURPLE),'BROWN':chr(BROWN),'PINK':chr(PINK),'DCYAN':chr(DK_CYAN),'GREY2':chr(GREY2),'LTGREEN':chr(LT_GREEN),'LTBLUE':chr(LT_BLUE),'GREY3':chr(GREY3),
            'LTGREY':chr(GREY3),'MGREY':chr(GREY2),'GREY':chr(GREY2),'DARK_CYAN':chr(DK_CYAN),'DARK_PURPLE':chr(DK_PURPLE),
            'FLASHON':'\x0f','FLASHOFF':'\x8f','ULINEON':'\x02','ULINEOFF':'\x82',
            'SPINNER':(lambda conn:conn.SetHold(),[('conn','_C')]),'BACK':chr(BACK)}}

t_multi =	{'PET64':{'CRSRL':chr(CRSR_LEFT),'CRSRU':chr(CRSR_UP),'CRSRR':chr(CRSR_RIGHT),'CRSRD':chr(CRSR_DOWN),'DEL':chr(DELETE),'INS':chr(INSERT),
            'POUND':chr(POUND),'PI':chr(PI),'HASH':chr(HASH),'HLINE':chr(HLINE),'VLINE':chr(VLINE),'CROSS':chr(CROSS),'LEFT-HASH':chr(LEFT_HASH), 'CHECKMARK': chr(CHECKMARK),
            'BOTTOM-HASH':chr(BOTTOM_HASH),'LARROW':'_','UARROW':'^','CBM-U':chr(COMM_U),'CBM-O':chr(COMM_O),'CBM-B':chr(COMM_B),'CBM-J':chr(COMM_J),'CBM-L':chr(COMM_L),
            'UL-CORNER':chr(UL_CORNER),'UR-CORNER':chr(UR_CORNER),'LL-CORNER':chr(LL_CORNER),'LR-CORNER':chr(LR_CORNER),
            'V-RIGHT':chr(V_RIGHT),'V-LEFT':chr(V_LEFT),'H-UP':chr(H_UP),'H-DOWN':chr(H_DOWN),
            'UL-QUAD':chr(UL_QUAD),'UR-QUAD':chr(UR_QUAD),'LL-QUAD':chr(LL_QUAD),'LR-QUAD':chr(LR_QUAD),'UL-LR-QUAD':chr(UL_LR_QUAD),
            'L-HALF':chr(L_HALF),'B-HALF':chr(B_HALF),'L-NARROW':chr(L_NARROW),'R-NARROW':chr(R_NARROW),'U-NARROW':chr(U_NARROW),'B-NARROW':chr(B_NARROW)}}

t_mono['PET264'].update(t_mono['PET64'])
t_multi['PET264'] = t_multi['PET64']
t_multi['PET20'] = t_multi['PET64']
t_multi['PET128'] = t_multi['PET64']

# Multiple replace
# https://stackoverflow.com/questions/6116978/how-to-replace-multiple-substrings-of-a-string
Urep = {'\u00d7':'x','\u00f7':'/','\u2014':'-','\u2013':'-','\u2019':"'",'\u2018':"'",'\u201c':'"','\u201d':'"','\u2022':'*'}
Urep = dict((re.escape(k), v) for k, v in Urep.items())

#######################################
# Petscii ASCII codec error handler
# Replace unknowns with a space
#######################################
def pethandler(e):
    char = b''
    if type(e) == UnicodeEncodeError:
        echar = e.object[e.start]
        if echar in '¿¡°':
            char = b' '
        elif echar == '\u2190':
            char = bytes([182])
        elif echar in NONPRINTABLE:
            char = bytes([ord(echar)])
    elif type(e) == UnicodeDecodeError:
        ...
    return (char,e.end)


######### Petscii encoder subclass #########
class PETencoder(Encoder):
    def __init__(self, name:str) -> None:
        super().__init__(name)
        self.encode = toPETSCII	#	Function to encode from ASCII/Unicode
        self.decode = toASCII	#	Function to decode to ASCII/Unicode
        self.non_printable = NONPRINTABLE	#	List of non printable characters
        self.nl	= '\r'			#	New line string/character
        self.nl_out	= '\r'		#	New line string/character (out)
        self.bs = chr(DELETE)	#	Backspace string/character
        self.back = chr(BACK)
        self.spinner = {'start':f'<CHR c={SPINNER}><CRSRL>',
                        'loop':None,
                        'stop':' <DEL>'}                          # Spinner sequence
        self.features = {'color':       True,   # Encoder supports color
                         'bgcolor':     1,      # Global background color
                         'charsets':    2,      # Number if character sets supported
                         'reverse':     True,   # Encoder supports reverse video
                         'blink':       False,  # Encoder supports blink/flash text
                         'underline':   False,  # Encoder supports underlined text
                         'cursor':      True,   # Encoder supports cursor movement/set. Including home position and screen clear
                         'scrollback':  True,   # Encoder supports scrolling back (down) the screen
                         'windows':     1       # Encoder support full width screen slice windows
                         }

    ############################################
    # Wordwrap text preserving control codes
    ############################################
    def wordwrap(self,text,split=False):
        codes = '\x05\x11\x12\x13\x14\x1c\x1d\x1e\x1f\x81\x90\x91\x92\x93\x94\x95\x96\x97\x98\x99\x9a\x9b\x9c\x9d\x9e\x9f'

        if split:
            out = []
        else:
            out = ''

        lines = text.split('\r')
        for line in lines:
            t_line = ''
            if len(line)!=0:
                space = self.txt_geo[0]  # Space left in line
                line = re.sub(r'(['+codes+r'])',r'\n\1\n', line)
                line = line if line[0]!='\n' else line[1:]
                words = re.split('\n+| ',line) # words = line.split(' ')
                pword = False
                for word in words:
                    if len(word) == 0:
                        # if pword or len(last) == 0:
                        #     space -= 1
                        t_line = t_line + ' '   # out = out + ' ' # Add space if last item was a word or a space 
                        pword= False
                        space -=1
                        #     # if space == 0:
                        #     #     space = self.txt_geo[0]
                    elif (32 <= ord(word[0]) <= 127) or (160 <= ord(word[0]) <= 253):   #Printable
                        if pword:
                            pword = False
                            space -= 1
                            t_line = t_line + ' '   # out = out + ' ' # Add space if last word was a _word_
                            if space == 0:
                                space = self.txt_geo[0]
                        if space - len(word) < 0:
                            t_line = t_line + '\r'  # out = out + '\r' + word
                            if split:
                                out.append(t_line)
                            else:
                                out = out + t_line
                            t_line = word
                            space = self.txt_geo[0] - len(word)
                        else:
                            t_line = t_line + word  # out = out + word
                            space -= len(word)
                        #Add space
                        if space != 0:
                            # out = out +' '
                            pword = True
                            # space -= 1
                        # if space == 0:
                        #     space = self.txt_geo[0]
                    elif word[0] in '\x05\x1c\x1e\x1f\x81\x90\x95\x96\x97\x98\x99\x9a\x9b\x9c\x9e\x9f\x11\x91\x94\x12\x92': #Colors, crsr up/down, INSERT, RVSON/OFF
                        #just add the code
                        t_line = t_line + word  # out = out + word
                        pword = False
                    elif word[0] in '\x13\x93': #HOME CLR
                        t_line = t_line + word  # out = out + word
                        space = self.txt_geo[0]
                        pword = False
                    elif word[0] in '\x14\x9d': #DELETE crsr left
                        t_line = t_line + word  # out = out + word
                        space = space+1 if space+1 <= self.txt_geo[0] else 1 # <- take into account going around to the previous line (being already at home not taken into account)
                        pword = False
                    elif word[0] == '\x1d': #crsr right
                        t_line = t_line + word  # out = out + word
                        pword = False
                        space -= 1
                        # if space == 0:
                        #     space = self.txt_geo[0]
                    else:
                        pword = False
                    if space == 0:
                        space = self.txt_geo[0]
                    last = word
                if space != 0:
                    t_line = t_line + '\r'  # out = out + '\r'
            else:
                t_line = t_line + '\r'  # out = out + '\r'
            if split:
                out.append(t_line)
            else:
                out = out + t_line
        return out

    def check_fit(self, filename):
        size = os.stat(filename).st_size-2
        with open(filename,'rb') as f:
            la = f.read(2)
            la = la[0]|(la[1]<<8)
        if la < self.bbuffer or la > self.tbuffer:
            return False
        elif la + size > self.tbuffer:
            return False
        return True
    
    def get_exec(self, filename):
        la = 0
        bin = None
        if self.check_fit(filename):
            with open(filename,'rb') as f:
                la = f.read(2)
                la = la[0]|(la[1]<<8)
                bin = f.read(-1)
        return (la,bin)

    ##############################################################################
    # Sanitize a given filename for compatibility with the client's filesystem
    # Input and output strings are not encoded
    ##############################################################################
    def sanitize_filename(self, filename):
        filename = filename[:16]
        filename = (unicodedata.normalize('NFKD',filename).encode('ascii','replace')).decode('ascii')
        filename = re.sub(':*?#"$','-',filename)
        return filename

    #########################################################################
    # Given a color control code, returns it's index in the color palette
    # or -1 if not found
    #########################################################################
    def color_index(self, code):
        return self.palette.get(code,-1)

    ######################################################################
    # Converts the result from imgcvt to a bytestream compatible with
    # the terminal. Ready to send.
    ###################################################################### 
    def get_bitmap_stream(self, bitmap_data, global_colors, border_color, gfxmode, lines, display):

        def value(item):
            # encode value
            if item == 255:
                v = b'$'
            elif item <= 0xd9:
                v = bytes([(item+0x26)%256])
            else:
                v = bytes([0x25,item])
            return v

        def section(data):
            result = b''
            pairs = [(ch, sum(1 for _ in group)) for ch, group in groupby(data)]
            for item,count in pairs:
                if count == 1: # Literal
                    result += value(item)
                else: # Run
                    while count > 0:    # Handle long counts
                        result += b' '
                        result += bytes([(count+0x26)%256]) if count <= 256 else bytes ([0x26]) # run count
                        result += value(item)
                        count -= 256
            return result

        binaryout = b''
        if self.name in ('PET64','PET264'): # Turbo56K
            alines = lines*(8//GFX_MODES[gfxmode]['attr'][1])   # <<<< This assumes a text line is 8 pixels tall

            # Screen mem byte count (C64) / Color data byte count (Plus4)
            tchars = (GFX_MODES[gfxmode]['out_size'][0]//(8//GFX_MODES[gfxmode]['bpp']))*lines
            # ColorRAM byte count (C64) / Luminance byte count (Plus4)
            tcolor = (GFX_MODES[gfxmode]['out_size'][0]//GFX_MODES[gfxmode]['attr'][0])*alines
            # Bitmap byte count
            tbytes = GFX_MODES[gfxmode]['out_size'][0]*GFX_MODES[gfxmode]['bpp']*lines    # <<<< This assumes a text line is 8 pixels tall

            binaryout = b'\x00'
            # Enter command mode
            binaryout += b'\xFF'
            # Set the transfer pointer + $10 (bitmap memory)
            binaryout += b'\x81\x10'
            # Transfer bitmap block + Byte count (low, high)
            binaryout += b'\x82'
            binaryout += tbytes.to_bytes(2,'little')	#Block size
            # Bitmap data
            binaryout += bitmap_data[0][0:tbytes] # Bitmap
            # Set the transfer pointer + $00 (screen memory)
            binaryout += b'\x81\x00'
            # Transfer screen block + Byte count (low, high)
            binaryout += b'\x82'
            binaryout += tchars.to_bytes(2,'little')	#Block size
            # Screen Data
            binaryout += bitmap_data[1][0:tchars] #Screen
            bgcolor = bytes([global_colors[1]]) if global_colors[1] != None else b'\x00'
            if border_color == None:
                border_color = b'\x00' if bgcolor == None else bgcolor
            border_color = bytes([border_color]) if type(border_color) == int else border_color
            if gfxmode in [gfxmodes.C64MULTI, gfxmodes.P4HI, gfxmodes.P4MULTI]:
                binaryout += b'\x81\x20'
                # Transfer color block + Byte count (low, high)
                binaryout += b'\x82'	# Color data
                binaryout += tcolor.to_bytes(2,'little')	# Block size
                binaryout += bitmap_data[2][0:tcolor]       # ColorRAM
            if display:
                if gfxmode == gfxmodes.C64MULTI:
                    # Switch to multicolor mode + Page number: 0 (default) + Border color: border + Background color: bgcolor
                    binaryout += b'\x92\x00'
                    binaryout += border_color
                    binaryout += bgcolor
                    if self.name == 'PET264':
                        binaryout += global_colors[4].to_bytes(1,'big')
                else:
                    # Switch to hires mode + Page number: 0 (default) + Border color: border
                    binaryout += b'\x91\x00'
                    binaryout += border_color
            # Exit command mode
            binaryout += b'\xFE'
        elif self.name=='PET64SR':    # SupeRES
            binaryout += b'\n\r@\\*'
            if gfxmode == gfxmodes.C64MULTI:
                binaryout += b'$'
                bgcolor = bytes([global_colors[1]]) if global_colors[1] != None else b'\x00'
                binaryout += bytes([bgcolor[0]+0x26])
                binaryout += section(bitmap_data[1])
                binaryout += section(bitmap_data[2])
                binaryout += section(bitmap_data[0])
            else:
                binaryout += b'#'
                binaryout += section(bitmap_data[1])
                binaryout += section(bitmap_data[0])
            ...
        return binaryout


    ###########################################################
    ### Encoder setup routine
    # Setup the required parameters for the given client id
    # Either automatically or by enquiring the user
    # Return None if no setup is necessary, or a customized
    # copy of the encoder object
    ###########################################################
    def setup(self, conn, id):
        sch = {b'C64CG':25,b'C64NT':24,b'C64HT':22}
        if self.name == 'PET64std':
            _copy = deepcopy(self)
            _copy.features['windows'] = 0
            _copy.features['scrollback'] = False
            _copy.spinner = {'start':'<UL-QUAD>',
                            'loop':['<DEL><UR-QUAD>','<DEL><LR-QUAD>','<DEL><LL-QUAD>','<DEL><UL-QUAD>'],
                            'stop':'<DEL>'}                          # Spinner sequence
            if id in sch:
                _copy.name = 'PET64CG'  # CCGMS compatible
                _copy.tml_mono['TEXT'] =(lambda page,border,background:'\x02'+ [k for k,v in PALETTE.items() if v == background][0] if len([k for k,v in PALETTE.items() if v == background])>0 else '',[('_R','_C'),('page',0),('border',0),('background',0)])
                if id == b'C64CG':
                    conn.SendTML('<RVSON>4<RVSOFF>0 or <RVSON>8<RVSOFF>0 columns? ')
                    columns = 40 if conn.ReceiveKey(['8','4']) == '4' else 80
                else:
                    columns = 40
                _copy.txt_geo = (columns,sch[id])
            elif id == b'C64CO':
                conn.SendTML('...<BR>')
                conn.Sendallbin(b'\x80\x80')    # Xgraphic handshake
                if conn.NBReceive(1,2) == b'\xba':
                    conn.SendTML('Xgraphic compatible Terminal')
                    _copy.name = 'PET64XG'
                    _copy.tml_mono['SCROLL'] = (self._scrollX ,[('_R','_C'),('rows',0)])
                    _copy.features['scrollback'] = True
                    lines = 24
                else:
                    lines = 25
                _copy.features['bgcolor'] = 0
                conn.SendTML(f'<BR>Screen lines? ({lines}): ')
                _copy.txt_geo = (40,conn.ReceiveInt(1,25,lines))
            elif id == b'C64SR':
                conn.Sendallbin(b'\n\r@\\\x09')    # SupeRES query
                # 40 5c 09 1b 5b 21 1b 5b 35 6e 
                if conn.NBReceive(2,2) == b'\x09\x09':
                    conn.SendTML('SupeRES compatible Terminal')
                    _copy.name = 'PET64SR'
                    _copy.gfxmodes = (gfxmodes.C64HI,gfxmodes.C64MULTI)
                _copy.features['bgcolor'] = 0
                _copy.txt_geo = (40,24)
                _copy.tml_mono['BACK'] = '\x5e'
                _copy.back = '\x5e'

            return _copy
        elif self.name == 'PET264std':
            ...
            return None
        elif self.name == 'PET128std':
            _copy = deepcopy(self)
            _copy.features.update({'underline':True,'blink':True,'bgcolor':0,'scrollback':False,'windows':0})
            # _copy.tml_mono['SCROLL'] = (self._scroll128 ,[('_R','_C'),('rows',0)])
            conn.SendTML(f'<HOME><HOME><CLR>Screen lines? (25): ')
            _copy.txt_geo = (80,conn.ReceiveInt(1,25,25))
            return _copy
        else:
            return None

    #################################
    # Xgraphic SCROLL replacement
    #################################
    def _scrollX(self,rows):
        if rows > 0:
            return (chr(0x80)+'V')*rows
        elif rows < 0:
            return (chr(0x80)+'W')*abs(rows)
        else:
            return ''
    
    ##########################################################
    # C128 SCROLL replacement
    # Do not use, unreliable due to expanded logical lines 
    ##########################################################
    def _scroll128(self,rows):
        if rows > 0:
            return ('\x13\x1bD')*rows
        elif rows < 0:
            return ('\x13\x1bI')*abs(rows)
        else:
            return ''

####################################################
# Convert ASCII/unicode text to PETSCII
# full = True for aditional glyph visual conversion
#        False for simple upper-lower case swapping
####################################################
def toPETSCII(text:str,full=True):
    if full:
        pattern = re.compile("|".join(Urep.keys()))
        text = pattern.sub(lambda m: Urep[re.escape(m.group(0))], text)
        text = (unicodedata.normalize('NFKD',text).encode('ascii','petspc')).decode('latin1')
        text = text.replace('|', chr(VLINE))
        text = text.replace('_', chr(164))
        text = text.replace(chr(182),'_')   # Left arrow (previously replaced from unicode to ¶ by pethandler())
    text = ''.join(c.lower() if c.isupper() else c.upper() for c in text)
    return(text)

###################################
# Convert PETSCII to ASCII/Unicode
###################################
def toASCII(text):
    text = ''.join(c if ord(c) < 160 or ord(c) >= 192 else chr(ord(c)-64) for c in text)  # transpose 160-191 for now
    text = ''.join(c if c not in NONPRINTABLE else '' for c in text)
    text = ''.join(chr(ord(c)-96) if ord(c)>192 else c for c in text)
    text = ''.join(c.lower() if c.isupper() else c.upper() for c in text)
    text = text.replace('_','\u2190')   # Left Arrow
    return(text)

###################################
# Register with the encoder module
###################################
def _Register():
    codecs.register_error('petspc',pethandler)  # Register encoder error handler.
    e0 = PETencoder('PET64')
    e0.clients = {b'default':'Retroterm 64',b'SL':'Retroterm 64 Swiftlink',b'SLU':'Retroterm 64 Ultimate-Swiftlink'}
    e0.tml_mono  = t_mono['PET64']
    e0.tml_multi = t_multi['PET64']
    e0.bbuffer = 0x02ed #Bottom of the buffer
    e0.tbuffer = 0xbfff #Top of the buffer
    e0.palette = PALETTE
    e0.colors = {'BLACK':0, 'WHITE':1, 'RED':2, 'CYAN':3, 'PURPLE':4, 'GREEN':5, 'BLUE':6,'YELLOW':7,
                 'ORANGE':8, 'BROWN':9, 'PINK':10, 'GREY1':11, 'GREY2':12, 'LIGHT_GREEN':13, 'LIGHT_BLUE':14, 'GREY3':15,
                 'LIGHT_GREY':15, 'DARK_GREY':11, 'MEDIUM_GREY':12, 'GREY':12,
                 'LTGREEN':13, 'LTBLUE':14}
    e0.def_gfxmode = gfxmodes.C64MULTI
    e0.gfxmodes = (gfxmodes.C64HI,gfxmodes.C64MULTI)
    e0.ctrlkeys = {'CRSRU':chr(CRSR_UP),'CRSRD':chr(CRSR_DOWN),'CRSRL':chr(CRSR_LEFT),'CRSRR':chr(CRSR_RIGHT),
                   'F1':chr(F1),'F2':chr(F2),'F3':chr(F3),'F4':chr(F4),'F5':chr(F5),'F6':chr(F6),'F7':chr(F7),'F8':chr(F8),
                   'HOME':chr(HOME),'CLEAR':chr(CLEAR),'DELETE':chr(DELETE),'INSERT':chr(INSERT),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER)}

    e1 = PETencoder('PET264')
    e1.clients = {b'P4':'Retroterm Plus/4'}
    e1.tml_mono  = t_mono['PET264']
    e1.tml_multi = t_multi['PET264']
    e1.bbuffer = 0x0800 #Bottom of the buffer
    e1.tbuffer = 0x6fff #Top of the buffer
    e1.palette = PALETTE264
    e1.colors = {'BLACK':0, 'WHITE':0x71, 'RED':0x32, 'CYAN':0x63, 'PURPLE':0x34, 'GREEN':0x45, 'BLUE':0x26, 'YELLOW':0x67,
                 'ORANGE':0x48, 'BROWN':0x29, 'PINK':0x52 , 'GREY1':0x31, 'GREY2':0x41 , 'LIGHT_GREEN':0x65, 'LIGHT_BLUE':0x46, 'GREY3':0x51,
                 'LIGHT_GREY':0x51, 'DARK_GREY':0x31, 'MEDIUM_GREY':0x41, 'GREY':0x41,
                 'DARK_GREEN':0x2F, 'MAGENTA':0x4B, 'DARK_RED':0x12,
                 'LTGREEN':0x65, 'LTBLUE':0x46}
    e1.def_gfxmode = gfxmodes.P4HI
    e1.gfxmodes = (gfxmodes.P4HI,gfxmodes.P4MULTI)
    e1.ctrlkeys = {'CRSRU':chr(CRSR_UP),'CRSRD':chr(CRSR_DOWN),'CRSRL':chr(CRSR_LEFT),'CRSRR':chr(CRSR_RIGHT),
                   'F1':chr(F1),'F2':chr(F2),'F3':chr(F3),'F4':chr(F4),'F5':chr(F5),'F6':chr(F6),'F7':chr(F7),'HELP':chr(HELP),
                   'HOME':chr(HOME),'CLEAR':chr(CLEAR),'DELETE':chr(DELETE),'INSERT':chr(INSERT),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),
                   'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER), 'ESC':chr(ESC)}
    e1.features['blink'] = True


    ### Non-Turbo56K encoders
    e2 = PETencoder('PET20std')
    e2.minT56Kver = 0
    e2.clients = {b'VCCG':'Commodore VIC-20'}
    e2.tml_mono  = t_mono['PET20'].copy()
    e2.tml_mono['AT'] =(lambda x,y:chr(HOME)+(chr(CRSR_DOWN)*y)+(chr(CRSR_RIGHT)*x),[('_R','_C'),('x',0),('y',0)])
    e2.tml_multi = t_multi['PET20']
    e2.ctrlkeys = {'CRSRU':chr(CRSR_UP),'CRSRD':chr(CRSR_DOWN),'CRSRL':chr(CRSR_LEFT),'CRSRR':chr(CRSR_RIGHT),'HOME':chr(HOME),'CLEAR':chr(CLEAR),
                   'DELETE':chr(DELETE),'INSERT':chr(INSERT),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER)}
    e2.txt_geo = (22,23)
    e2.features['bgcolor'] = 0
    e2.features['scrollback'] = False
    e2.features['window'] = 0
    e2.palette = PALETTE20
    e2.colors = {'BLACK':0, 'WHITE':1, 'RED':2, 'CYAN':3, 'PURPLE':4, 'GREEN':5, 'BLUE':6, 'YELLOW':7}
                #  'ORANGE':8, 'LIGHT_ORANGE':9, 'LIGHT_RED':10, 'LIGHT_CYAN':11, 'LIGHT_PURPLE':12, 'LIGHT_GREEN':13,
                #  'LIGHT_BLUE':14, 'LIGHT_YELLOW':15, 'PINK':10}
    
    e3 = PETencoder('PET64std')
    e3.minT56Kver = 0
    e3.clients = {b'C64CG':'Commodore 64 CCGMS', b'C64NT':'Commodore 64 Novaterm', b'C64HT':'Commodore 64 Handyterm',
                  b'C64SR':'Commodore 64 SupeRES', b'C64CO':'Other Commodore 64 color terminal'}
    e3.tml_mono = t_mono['PET64'].copy()
    e3.tml_mono['AT'] =(lambda x,y:chr(HOME)+(chr(CRSR_DOWN)*y)+(chr(CRSR_RIGHT)*x),[('_R','_C'),('x',0),('y',0)])
    e3.tml_multi = t_multi['PET64']
    e3.ctrlkeys = e2.ctrlkeys
    e3.palette = PALETTE
    e3.colors  = e0.colors
    e3.def_gfxmode = gfxmodes.C64MULTI
    e3.gfxmodes = ()

    e4 = PETencoder('PET264std')
    e4.minT56Kver = 0
    e4.clients = {b'P4MT':'Plus/4 Microterm'}
    e4.tml_mono = t_mono['PET264'].copy()
    e4.tml_mono['AT'] =(lambda x,y:chr(HOME)+(chr(CRSR_DOWN)*y)+(chr(CRSR_RIGHT)*x),[('_R','_C'),('x',0),('y',0)])
    e4.tml_multi = t_multi['PET264']
    e4.ctrlkeys = {'CRSRU':chr(CRSR_UP),'CRSRD':chr(CRSR_DOWN),'CRSRL':chr(CRSR_LEFT),'CRSRR':chr(CRSR_RIGHT),
                   'HOME':chr(HOME),'CLEAR':chr(CLEAR),'DELETE':chr(DELETE),'INSERT':chr(INSERT),'RVSON':chr(RVS_ON),'RVSOFF':chr(RVS_OFF),
                   'UPPER':chr(TOUPPER),'LOWER':chr(TOLOWER), 'ESC':chr(ESC)}
    e4.palette = PALETTE
    e4.colors  = e0.colors
    e4.def_gfxmode = gfxmodes.P4HI
    e4.gfxmodes = ()
    e4.features['bgcolor'] = 0
    e4.features['blink'] = True
    e4.features['scrollback'] = False

    e5 = PETencoder('PET128std')
    e5.minT56Kver = 0
    e5.clients = {b'C128CG':'Commodore 128 80 column color terminal'}
    e5.tml_mono = t_mono['PET128'].copy()
    e5.tml_mono['AT'] =(lambda x,y:chr(HOME)+(chr(CRSR_DOWN)*y)+(chr(CRSR_RIGHT)*x),[('_R','_C'),('x',0),('y',0)])
    e5.tml_multi = t_multi['PET128']
    e5.ctrlkeys = e2.ctrlkeys
    e5.palette = PALETTE128
    e5.colors  = {'BLACK':0, 'GREY2':1, 'BLUE':2, 'LTBLUE':3, 'GREEN':4, 'LTGREEN':5, 'CKCYAN':6,'CYAN':7,
                 'RED':8, 'PINK':9, 'DKPURPLE':10, 'PURPLE':11, 'BROWN':12, 'YELLOW':13, 'GREY3':14, 'WHITE':15,
                 'LIGHT_GREY':14, 'MEDIUM_GREY':1, 'GREY':1,
                 'LIGHT_GREEN':5, 'LIGHT_BLUE':3}
    e5.def_gfxmode = gfxmodes.C64MULTI
    e5.gfxmodes = ()
    return [e0,e1,e2,e3,e4,e5]  #Each encoder module can return more than one encoder object.

#####
