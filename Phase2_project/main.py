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
        self.EX = {"nop": False, "instr": " ", "Read_data1": 0, "Read_data2": 0, 
                   "Imm": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "is_I_type": False, 
                   "rd_mem": 0, "wrt_mem": 0, "alu_op": 0, "wrt_enable": 0}
        self.MEM = {"nop": False, "ALUresult": 0, "Store_data": 0, "Rs": 0, "Rt": 0, 
                    "Wrt_reg_addr": 0, "rd_mem": 0, "wrt_mem": 0, "wrt_enable": 0}
        self.WB = {"nop": False, "Wrt_data": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, 
                   "wrt_enable": 0}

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
        self.instruction_num = 0

        self.state.IF = {"nop": False, "PC": 0}
        self.state.ID = {"nop": True, "Instr": 0}
        self.state.EX = {"nop": True, "Instr": " ", "Read_data1": 0, "Read_data2": 0, "Imm": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "is_I_type": False, "rd_mem": 0, "wrt_mem": 0, "alu_op": 0, "wrt_enable": 0}
        self.state.MEM = {"nop": True, "ALUresult": 0, "Store_data": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "rd_mem": 0, "wrt_mem": 0, "wrt_enable": 0}
        self.state.WB = {"nop": True, "Wrt_data": 0, "Rs": 0, "Rt": 0, "Wrt_reg_addr": 0, "wrt_enable": 0}

    def step(self):
        # Your implementation
        # --------------------- WB stage ---------------------
        if not self.state.WB["nop"]:
            wrt_enable = self.state.WB["wrt_enable"]
            wrt_reg_addr = self.state.WB["Wrt_reg_addr"]
            wrt_data = self.state.WB["Wrt_data"]
            if wrt_enable and wrt_reg_addr != 0:
                self.myRF.writeRF(wrt_reg_addr, wrt_data)
        #print(f"WB Stage: Wrt_Enable={self.state.WB['wrt_enable']}, Wrt_Reg_Addr={self.state.WB['Wrt_reg_addr']}, Wrt_Data={self.state.WB['Wrt_data']}")

        # --------------------- MEM stage --------------------
        if not self.state.MEM["nop"]:
            alu_result = self.state.MEM["ALUresult"]
            rd_mem = self.state.MEM["rd_mem"]
            wrt_mem = self.state.MEM["wrt_mem"]
            wrt_enable = self.state.MEM["wrt_enable"]
            wrt_reg_addr = self.state.MEM["Wrt_reg_addr"]
            store_data = self.state.MEM["Store_data"]
            rs = self.state.MEM["Rs"]
            rt = self.state.MEM["Rt"]
            loaded_data = 0 

            if rd_mem:  # Load
                for i in range(4):
                    byte = int(self.ext_dmem.readInstr(alu_result + i), 16)
                    loaded_data = (loaded_data << 8) | byte

            if wrt_mem:  # Store 
                for i in range(4): 
                    byte = (store_data >> (24 - (i * 8))) & 0xFF
                    self.ext_dmem.writeDataMem(alu_result + i, hex(byte)[2:].zfill(2))

            # Pass results to the WB stage
            self.nextState.WB.update({
                "nop": self.state.MEM["nop"],
                "Wrt_data": loaded_data if rd_mem else self.state.MEM["ALUresult"], 
                "Wrt_reg_addr": wrt_reg_addr,
                "Rs": rs,
                "Rt": rt,
                "wrt_enable": wrt_enable
            })
        else:
            self.nextState.WB = {
            "nop": True,
            "Wrt_data": 0,
            "Wrt_reg_addr": 0,
            "Rs": 0,
            "Rt": 0,
            "wrt_enable": 0
        }
        #print(f"MEM Stage: rd_mem={self.state.MEM['rd_mem']}, wrt_mem={self.state.MEM['wrt_mem']}, ALUresult={self.state.MEM['ALUresult']}")
    
        # --------------------- EX stage ---------------------
        stall_ex = False
        if not self.state.EX["nop"]:
            alu_result = 0
            read_data1 = self.state.EX["Read_data1"]
            read_data2 = self.state.EX["Read_data2"]
            imm = self.state.EX["Imm"]
            alu_op = self.state.EX["alu_op"]
            is_I_type = self.state.EX["is_I_type"]
            rd_mem = self.state.EX["rd_mem"]
            wrt_mem = self.state.EX["wrt_mem"]
            wrt_enable = self.state.EX["wrt_enable"]
            rs = self.state.EX["Rs"]
            rt = self.state.EX["Rt"]
            wrt_reg_addr = self.state.EX["Wrt_reg_addr"]
            branch_target = 0

            #RAW Hazard Handling
            if self.state.MEM["wrt_enable"] and self.state.MEM["Wrt_reg_addr"] != 0:
                if self.state.MEM["Wrt_reg_addr"] == rs:
                    read_data1 = self.state.MEM["ALUresult"]
                if self.state.MEM["Wrt_reg_addr"] == rt:
                    read_data2 = self.state.MEM["ALUresult"]

            if self.state.WB["wrt_enable"] and self.state.WB["Wrt_reg_addr"] != 0:
                if self.state.WB["Wrt_reg_addr"] == rs:
                    read_data1 = self.state.WB["Wrt_data"]
                elif self.state.MEM["Wrt_reg_addr"] == rs:  # MEM not done
                    stall_ex = True

                if self.state.WB["Wrt_reg_addr"] == rt:
                    read_data2 = self.state.WB["Wrt_data"]
                elif self.state.MEM["Wrt_reg_addr"] == rt:  # MEM not done
                    stall_ex = True

            if stall_ex:
                self.nextState.EX = self.state.EX  # Stall EX stage
                self.nextState.MEM["nop"] = True

            else: 
                if alu_op == 0:  # ADD / ADDI
                    alu_result = read_data1 + (imm if is_I_type else read_data2)
                elif alu_op == 1:  # SUB
                    alu_result = read_data1 - read_data2
                elif alu_op == 2:  # XOR / XORI
                    alu_result = read_data1 ^ (imm if is_I_type else read_data2)
                elif alu_op == 3:  # OR / ORI
                    alu_result = read_data1 | (imm if is_I_type else read_data2)
                elif alu_op == 4:  # AND / ANDI
                    alu_result = read_data1 & (imm if is_I_type else read_data2)
                elif alu_op == 6:
                    branch_target = self.state.IF["PC"] + imm  
                    alu_result = self.state.IF["PC"] + 4
                
                if rd_mem or wrt_mem:  # LW or SW
                    alu_result = read_data1 + imm
                # Update MEM stage
                self.nextState.MEM.update({
                    "nop": self.state.EX["nop"],
                    "ALUresult": alu_result, 
                    "Store_data": read_data2,  
                    "Rs": rs,
                    "Rt": rt,
                    "Wrt_reg_addr": wrt_reg_addr,
                    "rd_mem": rd_mem,
                    "wrt_mem": wrt_mem,
                    "wrt_enable": wrt_enable
                })
        else:
            self.nextState.MEM = {
                "nop": True,
                "ALUresult": 0,
                "Store_data": 0,
                "Rs": 0,
                "Rt": 0,
                "Wrt_reg_addr": 0,
                "rd_mem": 0,
                "wrt_mem": 0,
                "wrt_enable": 0
            }

        # --------------------- ID stage ---------------------
        if not self.state.ID["nop"]:
            instr = self.state.ID["Instr"]
            opcode = instr & 0x7F  # Bits 0–6
            rd = (instr >> 7) & 0x1F  # Bits 7–11
            funct3 = (instr >> 12) & 0x07  # Bits 12–14
            rs1 = (instr >> 15) & 0x1F  # Bits 15–19
            rs2 = (instr >> 20) & 0x1F  # Bits 20–24
            funct7 = (instr >> 25) & 0x7F  # Bits 25–31
            imm = 0
            
            #Hazard Detection Unit
            ex_hazard_rs1 = self.state.EX["wrt_enable"] and self.state.EX["Wrt_reg_addr"] != 0 and (self.state.EX["Wrt_reg_addr"] == rs1)
            ex_hazard_rs2 = self.state.EX["wrt_enable"] and self.state.EX["Wrt_reg_addr"] != 0 and (self.state.EX["Wrt_reg_addr"] == rs2)
            mem_hazard_rs1 = self.state.MEM["wrt_enable"] and self.state.MEM["Wrt_reg_addr"] != 0 and (self.state.MEM["Wrt_reg_addr"] == rs1)
            mem_hazard_rs2 = self.state.MEM["wrt_enable"] and self.state.MEM["Wrt_reg_addr"] != 0 and (self.state.MEM["Wrt_reg_addr"] == rs2)

            if ex_hazard_rs1 or ex_hazard_rs2 or mem_hazard_rs1 or mem_hazard_rs2:
                self.nextState.IF["nop"] = True  # Stall IF
                self.nextState.ID["nop"] = True  # Stall ID
                self.nextState.EX = self.state.EX
                self.nextState.IF["PC"] = self.state.IF["PC"] 
                #print(f"Stalling pipeline: Hazard detected for Rs1={rs1}, Rs2={rs2}")

            else:
                self.nextState.IF["nop"] = False
                self.nextState.ID["nop"] = False
                read_data1 = self.myRF.readRF(rs1)
                read_data2 = self.myRF.readRF(rs2)

                if opcode in [0b0010011, 0b0000011]:  # I-type
                    imm = self.sign_extend((instr >> 20) & 0xFFF, 12)
                elif opcode == 0b0100011:  # S-type
                    imm = self.sign_extend(((instr >> 7) & 0x1F) | ((instr >> 25) << 5), 12)
                elif opcode == 0b1100011:  # B-type
                    imm = self.sign_extend(((instr >> 7) & 0x1E) |
                                            ((instr >> 20) & 0x7E0) |
                                            ((instr >> 19) & 0x1000) | 
                                            ((instr >> 11) & 0x800), 13)
                    if funct3 == 0b000 and read_data1 == read_data2:  # BEQ
                        self.nextState.IF["PC"] = self.state.IF["PC"] + imm
                        self.nextState.ID["nop"] = True
                    elif funct3 == 0b001 and read_data1 != read_data2:  # BNE
                        self.nextState.IF["PC"] = self.state.IF["PC"] + imm
                        self.nextState.ID["nop"] = True
                elif opcode == 0b1101111:  # J-type
                    imm = self.sign_extend(((instr >> 12) & 0xFF) | 
                                        ((instr >> 20) & 0x1) |
                                            ((instr >> 21) & 0x3FF) | 
                                            ((instr >> 31) << 20), 21)

                is_I_type = opcode in [0b0010011, 0b0000011]
                rd_mem = opcode == 0b0000011  # LW
                wrt_mem = opcode == 0b0100011  # SW
                wrt_enable = opcode in [0b0110011, 0b0010011, 0b0000011]  # R, I, LW
                alu_op = 0  

                if opcode == 0b0110011:  # R-type
                    if funct3 == 0b000:  # ADD or SUB
                        if funct7 == 0b0100000:
                            alu_op = 1
                        else:
                            alu_op = 0
                    elif funct3 == 0b100:  # XOR
                        alu_op = 2
                    elif funct3 == 0b110:  # OR
                        alu_op = 3
                    elif funct3 == 0b111:  # AND
                        alu_op = 4
                elif opcode == 0b0010011:  # I-type
                    if funct3 == 0b000:  # ADDI
                        alu_op = 0
                    elif funct3 == 0b100:  # XORI
                        alu_op = 2
                    elif funct3 == 0b110:  # ORI
                        alu_op = 3
                    elif funct3 == 0b111:  # ANDI
                        alu_op = 4
                elif opcode in [0b1100011, 0b1101111]:  # Branch or JAL
                    alu_op = 5
                #print(f"ID Stage: EX_Hazard_Rs1={ex_hazard_rs1}, EX_Hazard_Rs2={ex_hazard_rs2}, MEM_Hazard_Rs1={mem_hazard_rs1}, MEM_Hazard_Rs2={mem_hazard_rs2}")

                self.nextState.EX.update({
                    "nop": self.state.ID["nop"],
                    "Read_data1": read_data1,
                    "Read_data2": read_data2,
                    "Imm": imm,
                    "Rs": rs1,
                    "Rt": rs2,
                    "Wrt_reg_addr": rd,
                    "is_I_type": is_I_type,
                    "rd_mem": rd_mem,
                    "wrt_mem": wrt_mem,
                    "alu_op": alu_op,
                    "wrt_enable": wrt_enable
                })
        else:
            self.nextState.EX = {
                "nop": True,
                "Read_data1": 0,
                "Read_data2": 0,
                "Imm": 0,
                "Rs": 0,
                "Rt": 0,
                "Wrt_reg_addr": 0,
                "is_I_type": False,
                "rd_mem": 0,
                "wrt_mem": 0,
                "alu_op": 0,
                "wrt_enable": 0
            }
        
        # --------------------- IF stage ---------------------
        if not self.state.IF["nop"]:
            pc = self.state.IF["PC"]
            instruction = self.ext_imem.readInstr(pc)
        
            if instruction is not None:
                instr = int(instruction, 16)
                self.nextState.ID["Instr"] = instr
                self.nextState.ID["nop"] = False
                self.nextState.IF["PC"] = pc + 4
                if instr & 0x7F == 0b1111111:  # Halt 
                    self.nextState.ID["nop"] = True 
                    self.nextState.IF["nop"] = True  
                    self.halted = True
            elif instruction is None:
                self.nextState.ID["nop"] = True
        else:
            self.nextState.ID["nop"] = True
            
        #print(f"IF Stage: nop={self.nextState.IF['nop']}, PC={self.nextState.IF['PC']}")

        #self.halted = True
        if self.state.IF["nop"] and self.state.ID["nop"] and self.state.EX["nop"] and self.state.MEM["nop"] and self.state.WB["nop"]:
                self.halted = True


        # print(f"Cycle {self.cycle}:")
        # print(f"  IF: {self.state.IF}")
        # print(f"  ID: {self.state.ID}")
        # print(f"  EX: {self.state.EX}")
        # print(f"  MEM: {self.state.MEM}")
        # print(f"  WB: {self.state.WB}")
        # print()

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
    num_cycles_fs = fsCore.cycle
    num_instructions = ssCore.instruction_count - 1
    #same # of instructions
    cpi = num_cycles / num_instructions
    ipc = num_instructions / num_cycles
    cpi_fs = num_cycles_fs / num_instructions
    ipc_fs = num_instructions / num_cycles_fs
    with open("PerformanceMetrics_Result.txt", "w") as f:
        f.write("-----------------------------Single Stage Core Performance Metrics-----------------------------\n")
        f.write(f"Number of cycles taken: {num_cycles}\n")
        f.write(f"Total Number of Instructions: {num_instructions}\n")
        f.write(f"Cycles per instruction: {cpi:.6f}\n")
        f.write(f"Instructions per cycle: {ipc:.6f}\n")
        f.write("-----------------------------Five Stage Core Performance Metrics-----------------------------\n")
        f.write(f"Number of cycles taken: {num_cycles_fs}\n")
        f.write(f"Total Number of Instructions: {num_instructions}\n")
        f.write(f"Cycles per instruction: {cpi_fs:.6f}\n")
        f.write(f"Instructions per cycle: {ipc_fs:.6f}\n")