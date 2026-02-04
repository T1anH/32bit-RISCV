import os
import argparse

MemSize = 1000 # memory size, in reality, the memory size should be 2^32, but for this lab, for the space resaon, we keep it as this large number, but the memory is still 32-bit addressable.

class InsMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        
        with open(ioDir + "\\imem.txt") as im:
            self.IMem = [data.replace("\n", "") for data in im.readlines()]

        self.IMem += ['0' * 8] * (MemSize - len(self.IMem))

    def readInstr(self, ReadAddress):
        #read instruction memory
        #return 32 bit hex val
        if ReadAddress < 0 or ReadAddress + 4 > MemSize:
            return None
        
        instruction_bytes = self.IMem[ReadAddress:ReadAddress + 4]
        instruction_joined = ''.join(instruction_bytes)
        instruction_hex = hex(int(instruction_joined, 2))[2:].zfill(8)
        return instruction_hex
          
class DataMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        self.ioDir = ioDir
        with open(ioDir + "\\dmem.txt") as dm:
            self.DMem = [data.replace("\n", "") for data in dm.readlines()]

        self.DMem += ['0' * 8] * (MemSize - len(self.DMem))

    def readInstr(self, ReadAddress):
        #read data memory
        #return 32 bit hex val
        if ReadAddress < 0 or ReadAddress > MemSize:
            return None 
        return hex(int(self.DMem[ReadAddress], 2))[2:].zfill(2)
        
    def writeDataMem(self, Address, WriteData):
        # write data into byte addressable memory
        if Address < 0 or Address > MemSize:
            return None
        binary_form = bin(int(WriteData, 16))[2:].zfill(8)

        self.DMem[Address] = binary_form

                     
    def outputDataMem(self):
        resPath = self.ioDir + "\\" + self.id + "_DMEMResult.txt"
        with open(resPath, "w") as rp:
            rp.writelines([str(data) + "\n" for data in self.DMem])

class RegisterFile(object):
    def __init__(self, ioDir):
        self.outputFile = ioDir + "RFResult.txt"
        self.Registers = [0x0 for i in range(32)]
    
    def readRF(self, Reg_addr):
        # Fill in
        if Reg_addr > 0 and Reg_addr < len(self.Registers):
            return self.Registers[Reg_addr]
        if Reg_addr == 0:
            return 0
        else:
            return None
    
    def writeRF(self, Reg_addr, Wrt_reg_data):
        # Fill in
        if Reg_addr >= 1 and Reg_addr < len(self.Registers):
            self.Registers[Reg_addr] = Wrt_reg_data
         
    def outputRF(self, cycle):
        op = ["-"*70+"\n", "State of RF after executing cycle:" + str(cycle) + "\n"]
        #op.extend([str(val)+"\n" for val in self.Registers])
        def to_twos_complement(val):
            val &= 0xFFFFFFFF
            if val & (1 << 31):
                val -= (1 << 32)
            return format(val & 0xFFFFFFFF, '032b')

        op.extend([to_twos_complement(val) + "\n" for val in self.Registers])
        if(cycle == 0): perm = "w"
        else: perm = "a"
        with open(self.outputFile, perm) as file:
            file.writelines(op)

class State(object):
    def __init__(self):
        self.IF = {"nop": False, "PC": 0}
        self.ID = {"nop": False, "Instr": 0}
        self.EX = {"nop": False, "Read_data1": 0, "Read_data2": 0, "Imm": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "is_I_type": False, "rd_mem": 0, 
                   "wrt_mem": 0, "alu_op": 0, "wrt_enable": 0}
        self.MEM = {"nop": False, "ALUresult": 0, "Store_data": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "rd_mem": 0, 
                   "wrt_mem": 0, "wrt_enable": 0}
        self.WB = {"nop": False, "Wrt_data": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "wrt_enable": 0}

class Core(object):
    def __init__(self, ioDir, imem, dmem):
        self.myRF = RegisterFile(ioDir)
        self.cycle = 0
        self.halted = False
        self.ioDir = ioDir
        self.state = State()
        self.nextState = State()
        self.ext_imem = imem
        self.ext_dmem = dmem

class SingleStageCore(Core):
    def __init__(self, ioDir, imem, dmem):
        super(SingleStageCore, self).__init__(ioDir + "\\SS_", imem, dmem)
        self.opFilePath = ioDir + "\\StateResult_SS.txt"
        self.instruction_count = 0

    def step(self):
        # Your implementation
        instruction = self.ext_imem.readInstr(self.state.IF["PC"])
        if instruction is None:
            self.halted = True
            self.nextState.IF["nop"] = True
            return
        
        instruction = int(instruction, 16)
        self.instruction_count += 1
        opcode = instruction & 0x7F
        if not self.halted and opcode != 0b1111111:
            self.nextState.IF["PC"] = self.state.IF["PC"] + 4

        if opcode == 0b0110011:  #R-type
            rd = (instruction >> 7) & 0x1F
            funct3 = (instruction >> 12) & 0x07
            rs1 = (instruction >> 15) & 0x1F
            rs2 = (instruction >> 20) & 0x1F
            funct7 = (instruction >> 25) & 0x7F
            if funct3 == 0b000:
                if funct7 == 0b0000000:  #ADD
                    result = self.myRF.readRF(rs1) + self.myRF.readRF(rs2)
                elif funct7 == 0b0100000:  #SUB
                    result = self.myRF.readRF(rs1) - self.myRF.readRF(rs2)
            elif funct3 == 0b100:  #XOR
                result = self.myRF.readRF(rs1) ^ self.myRF.readRF(rs2)
            elif funct3 == 0b110:  #OR
                result = self.myRF.readRF(rs1) | self.myRF.readRF(rs2)
            elif funct3 == 0b111:  #AND
                result = self.myRF.readRF(rs1) & self.myRF.readRF(rs2)
            self.myRF.writeRF(rd, result)

        elif opcode == 0b0010011:  #I-type 
            rd = (instruction >> 7) & 0x1F
            funct3 = (instruction >> 12) & 0x07
            rs1 = (instruction >> 15) & 0x1F
            imm = self.sign_extend(instruction >> 20, 12)

            if funct3 == 0b000:  #ADDI
                result = self.myRF.readRF(rs1) + imm
            elif funct3 == 0b100:  #XORI
                result = self.myRF.readRF(rs1) ^ imm
            elif funct3 == 0b110:  #ORI
                result = self.myRF.readRF(rs1) | imm
            elif funct3 == 0b111:  #ANDI
                result = self.myRF.readRF(rs1) & imm
            self.myRF.writeRF(rd, result)

        elif opcode == 0b0000011:  #I-type Load
            rd = (instruction >> 7) & 0x1F
            funct3 = (instruction >> 12) & 0x07
            rs1 = (instruction >> 15) & 0x1F
            imm = self.sign_extend(instruction >> 20, 12)
            if funct3 == 0b000:  #LW
                address = self.myRF.readRF(rs1) + imm
                result = 0
                for i in range(4):
                    byte = int(self.ext_dmem.readInstr(address + i), 16)
                    result = (result << 8) | byte
                self.myRF.writeRF(rd, result)


        elif opcode == 0b0100011:  #S-type
            imm = ((instruction >> 7) & 0x1F) | ((instruction >> 25) << 5)
            imm = self.sign_extend(imm, 12)
            rs1 = (instruction >> 15) & 0x1F
            rs2 = (instruction >> 20) & 0x1F
            funct3 = (instruction >> 12) & 0x07

            if funct3 == 0b010:  #SW
                address = self.myRF.readRF(rs1) + imm
                data = self.myRF.readRF(rs2)
                for i in range(4):
                    byte = (data >> (24 -(i * 8))) & 0xFF
                    self.ext_dmem.writeDataMem(address + i, hex(byte)[2:].zfill(2))

        elif opcode == 0b1100011:  #B-type
            imm = ((instruction >> 7) & 0x1E) | ((instruction >> 20) & 0x7E0) | \
                  ((instruction << 4) & 0x800) | ((instruction >> 19) & 0x1000)
            imm = self.sign_extend(imm, 13)
            rs1 = (instruction >> 15) & 0x1F
            rs2 = (instruction >> 20) & 0x1F
            funct3 = (instruction >> 12) & 0x07

            if funct3 == 0b000:  #BEQ
                if self.myRF.readRF(rs1) == self.myRF.readRF(rs2):
                    #print("BEQ")
                    #print(self.state.IF["PC"])
                    self.nextState.IF["PC"] = self.state.IF["PC"] - 4
                    self.nextState.IF["PC"] = self.state.IF["PC"] + imm 

            elif funct3 == 0b001:  #BNE
                if self.myRF.readRF(rs1) != self.myRF.readRF(rs2):
                    #print("BNE")
                    #print(self.state.IF["PC"])
                    self.nextState.IF["PC"] = self.state.IF["PC"] - 4
                    self.nextState.IF["PC"] = self.state.IF["PC"] + imm 

        elif opcode == 0b1101111:  #J-type
            rd = (instruction >> 7) & 0x1F
            imm = ((instruction >> 20) & 0x7FE) | ((instruction >> 9) & 0x800) | \
                  (instruction & 0xFF000) | ((instruction >> 11) & 0x100000)
            imm = self.sign_extend(imm, 21)

            self.myRF.writeRF(rd, self.state.IF["PC"])
            self.nextState.IF["PC"] = self.state.IF["PC"] - 4
            self.nextState.IF["PC"] = self.state.IF["PC"] + imm

        elif opcode == 0b1111111:  #HALT
            self.halted = True
            self.nextState.IF["nop"] = True
            self.nextState.IF["PC"] = self.state.IF["PC"]

            
        self.myRF.outputRF(self.cycle) # dump RF
        self.printState(self.nextState, self.cycle) # print states after executing cycle 0, cycle 1, cycle 2 ... 
          
        self.state = self.nextState #The end of the cycle and updates the current state with the values calculated in this cycle
        self.cycle += 1

    def sign_extend(self, value, bits):
        if value & (1 << (bits - 1)):
            value -= (1 << bits)
        return value

    def printState(self, state, cycle):
        printstate = ["-"*70+"\n", "State after executing cycle: " + str(cycle) + "\n"]
        printstate.append("IF.PC: " + str(state.IF["PC"]) + "\n")
        printstate.append("IF.nop: " + str(state.IF["nop"]) + "\n")
        
        if(cycle == 0): perm = "w"
        else: perm = "a"
        with open(self.opFilePath, perm) as wf:
            wf.writelines(printstate)
    
class FiveStageCore(Core):
    def __init__(self, ioDir, imem, dmem):
        super(FiveStageCore, self).__init__(ioDir + "\\FS_", imem, dmem)
        self.opFilePath = ioDir + "\\StateResult_FS.txt"

    def step(self):
        # Your implementation
        # --------------------- WB stage ---------------------
        
        
        
        # --------------------- MEM stage --------------------
        
        
        
        # --------------------- EX stage ---------------------
        
        
        
        # --------------------- ID stage ---------------------
        
        
        
        # --------------------- IF stage ---------------------
        
        self.halted = True
        if self.state.IF["nop"] and self.state.ID["nop"] and self.state.EX["nop"] and self.state.MEM["nop"] and self.state.WB["nop"]:
            self.halted = True
        
        self.myRF.outputRF(self.cycle) # dump RF
        self.printState(self.nextState, self.cycle) # print states after executing cycle 0, cycle 1, cycle 2 ... 
        
        self.state = self.nextState #The end of the cycle and updates the current state with the values calculated in this cycle
        self.cycle += 1

    def printState(self, state, cycle):
        printstate = ["-"*70+"\n", "State after executing cycle: " + str(cycle) + "\n"]
        printstate.extend(["IF." + key + ": " + str(val) + "\n" for key, val in state.IF.items()])
        printstate.extend(["ID." + key + ": " + str(val) + "\n" for key, val in state.ID.items()])
        printstate.extend(["EX." + key + ": " + str(val) + "\n" for key, val in state.EX.items()])
        printstate.extend(["MEM." + key + ": " + str(val) + "\n" for key, val in state.MEM.items()])
        printstate.extend(["WB." + key + ": " + str(val) + "\n" for key, val in state.WB.items()])

        if(cycle == 0): perm = "w"
        else: perm = "a"
        with open(self.opFilePath, perm) as wf:
            wf.writelines(printstate)

if __name__ == "__main__":
     
    #parse arguments for input file location
    parser = argparse.ArgumentParser(description='RV32I processor')
    parser.add_argument('--iodir', default="", type=str, help='Directory containing the input files.')
    args = parser.parse_args()

    ioDir = os.path.abspath(args.iodir)
    print("IO Directory:", ioDir)

    imem = InsMem("Imem", ioDir)
    dmem_ss = DataMem("SS", ioDir)
    dmem_fs = DataMem("FS", ioDir)
    
    ssCore = SingleStageCore(ioDir, imem, dmem_ss)
    fsCore = FiveStageCore(ioDir, imem, dmem_fs)

    while(True):
        if not ssCore.halted:
            ssCore.step()
        
        if not fsCore.halted:
            fsCore.step()

        if ssCore.halted and fsCore.halted:
            ssCore.step()
            fsCore.step()
            break
    
    # dump SS and FS data mem.
    dmem_ss.outputDataMem()
    dmem_fs.outputDataMem()

    num_cycles = ssCore.cycle
    num_instructions = ssCore.instruction_count - 1
    cpi = num_cycles / num_instructions
    ipc = num_instructions / num_cycles
    with open("PerformanceMetrics_Result.txt", "w") as f:
        f.write("-----------------------------Single Stage Core Performance Metrics-----------------------------\n")
        f.write(f"Number of cycles taken: {num_cycles}\n")
        f.write(f"Total Number of Instructions: {num_instructions}\n")
        f.write(f"Cycles per instruction: {cpi:.6f}\n")
        f.write(f"Instructions per cycle: {ipc:.6f}\n")