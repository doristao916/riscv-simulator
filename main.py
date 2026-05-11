import os
import argparse

MemSize = 1000 # memory size, in reality, the memory size should be 2^32, but for this lab, for the space resaon, we keep it as this large number, but the memory is still 32-bit addressable.

class InsMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        
        with open(ioDir + "\\imem.txt") as im:
            self.IMem = [data.replace("\n", "") for data in im.readlines()]

    def readInstr(self, ReadAddress):
        if ReadAddress + 4 > len(self.IMem):
            print(f"Warning: ReadAddress {ReadAddress} out of bounds.")
            return 0  
        instr = ''.join(self.IMem[ReadAddress:ReadAddress + 4])
        if not instr.strip():  
            print(f"Warning: Empty instruction at address {ReadAddress}.")
            return 0
        return int(instr, 16) 
          
class DataMem(object):
    def __init__(self, name, ioDir):
        self.id = name
        self.ioDir = ioDir
        with open(ioDir + "\\dmem.txt") as dm:
            self.DMem = [data.replace("\n", "") for data in dm.readlines()]

    def readInstr(self, ReadAddress):
        if ReadAddress < 0 or ReadAddress >= len(self.IMem):
            print(f"Warning: ReadAddress {ReadAddress} out of bounds.")
            return 0  
        instr = ''.join(self.IMem[ReadAddress:ReadAddress + 4])
        if not instr.strip():
            print(f"Warning: Empty instruction at address {ReadAddress}.")
            return 0
        return int(instr, 16)

        
    def writeDataMem(self, Address, WriteData):
        # write data into byte addressable memory
        if type(Address) != int:
            Address = int(Address, 2)
        if type(WriteData) != str:
            WriteData = bin(WriteData)[2:]
        
        for i in range(4):
            self.DMem[Address+i] = WriteData[8*i :8*(i+1)]
                     
    def outputDataMem(self):
        resPath = self.ioDir + "\\" + self.id + "_DMEMResult.txt"
        with open(resPath, "w") as rp:
            rp.writelines([str(data) + "\n" for data in self.DMem])

class RegisterFile(object):
    def __init__(self, ioDir):
        self.outputFile = os.path.join(ioDir, "RFResult.txt")
        
        # 动态创建路径
        output_dir = os.path.dirname(self.outputFile)
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        self.Registers = [0x0 for i in range(32)]

    def readRF(self, Reg_addr):
        reg_addr = int(Reg_addr, 2) if isinstance(Reg_addr, str) else Reg_addr
        return self.Registers[reg_addr]

    def writeRF(self, Reg_addr, Wrt_reg_data):
        Reg_addr = int(Reg_addr, 2) if isinstance(Reg_addr, str) else Reg_addr
        print("write RF: ", Wrt_reg_data, "to ", Reg_addr)
        if Reg_addr != 0:
            self.Registers[Reg_addr] = Wrt_reg_data

    def outputRF(self, cycle):
        op = ["-" * 70 + "\n", "State of RF after executing cycle:" + str(cycle) + "\n"]
        op.extend([str(val) + "\n" for val in self.Registers])
        perm = "w" if cycle == 0 else "a"
        
        
        output_dir = os.path.dirname(self.outputFile)
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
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

    def step(self):
        
        if self.state.IF["PC"] >= len(self.ext_imem.IMem):
            print("PC out of bounds. Halting execution.")
            self.halted = True
            return  

        # Instruction Fetch (IF)
        instr = self.ext_imem.readInstr(self.state.IF["PC"])

        
        next_PC = self.state.IF["PC"] + 4

        # Decode
        opcode = instr & 0x7F
        rd = (instr >> 7) & 0x1F
        funct3 = (instr >> 12) & 0x07
        rs1 = (instr >> 15) & 0x1F
        rs2 = (instr >> 20) & 0x1F
        funct7 = (instr >> 25)
        imm_i = (instr >> 20) & 0xFFF
        imm_s = ((instr >> 25) << 5) | ((instr >> 7) & 0x1F)
        imm_b = ((instr >> 31) << 12) | (((instr >> 7) & 0x1) << 11) | (((instr >> 25) & 0x3F) << 5) | (((instr >> 8) & 0xF) << 1)
        imm_j = ((instr >> 31) << 20) | (((instr >> 12) & 0xFF) << 12) | (((instr >> 20) & 0x1) << 11) | (((instr >> 21) & 0x3FF) << 1)

        #  immediate values
        imm_i = imm_i | (-(imm_i & 0x800) << 1)  
        imm_s = imm_s | (-(imm_s & 0x800) << 1)  
        imm_b = imm_b | (-(imm_b & 0x1000) << 1) 
        imm_j = imm_j | (-(imm_j & 0x100000) << 1)  

        # Execute based on instruction type
        if opcode == 0x33:  # R-type 
            if funct3 == 0x0 and funct7 == 0x00:  # ADD
                result = self.myRF.readRF(rs1) + self.myRF.readRF(rs2)
            elif funct3 == 0x0 and funct7 == 0x20:  # SUB
                result = self.myRF.readRF(rs1) - self.myRF.readRF(rs2)
            elif funct3 == 0x4:  # XOR
                result = self.myRF.readRF(rs1) ^ self.myRF.readRF(rs2)
            elif funct3 == 0x6:  # OR
                result = self.myRF.readRF(rs1) | self.myRF.readRF(rs2)
            elif funct3 == 0x7:  # AND
                result = self.myRF.readRF(rs1) & self.myRF.readRF(rs2)
            self.myRF.writeRF(rd, result)

        elif opcode == 0x13:  
            if funct3 == 0x0:  # ADDI
                result = self.myRF.readRF(rs1) + imm_i
            elif funct3 == 0x4:  # XORI
                result = self.myRF.readRF(rs1) ^ imm_i
            elif funct3 == 0x6:  # ORI
                result = self.myRF.readRF(rs1) | imm_i
            elif funct3 == 0x7:  # ANDI
                result = self.myRF.readRF(rs1) & imm_i
            self.myRF.writeRF(rd, result)

        elif opcode == 0x3:  
            if funct3 == 0x2:  # LW
                address = self.myRF.readRF(rs1) + imm_i
                data = self.ext_dmem.readDataMem(address)
                self.myRF.writeRF(rd, data)

        elif opcode == 0x23: 
            if funct3 == 0x2:  # SW
                address = self.myRF.readRF(rs1) + imm_s
                data = self.myRF.readRF(rs2)
                self.ext_dmem.writeDataMem(address, data)

        elif opcode == 0x63:  #  (BEQ, BNE)
            if funct3 == 0x0:  # BEQ
                if self.myRF.readRF(rs1) == self.myRF.readRF(rs2):
                    next_PC = self.state.IF["PC"] + imm_b  
            elif funct3 == 0x1:  # BNE
                if self.myRF.readRF(rs1) != self.myRF.readRF(rs2):
                    next_PC = self.state.IF["PC"] + imm_b 

        elif opcode == 0x6F:  # JAL
            self.myRF.writeRF(rd, self.state.IF["PC"] + 4)
            next_PC = self.state.IF["PC"] + imm_j  

        elif opcode == 0x73:  # HALT
            print("HALT instruction encountered.")
            self.halted = True

        
        self.state.IF["PC"] = next_PC

        
        self.myRF.outputRF(self.cycle)  
        self.printState(self.nextState, self.cycle)  

        
        self.state = self.nextState
        self.cycle += 1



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
        super(FiveStageCore, self).__init__(os.path.join(ioDir, "FS_"), imem, dmem)
        self.opFilePath = os.path.join(ioDir, "StateResult_FS.txt")
        self.total_instructions = 0
        self.total_cycles = 0

    def step(self):
        # Increment cycle count
        self.total_cycles += 1

        # --------------------- WB stage ---------------------
        if not self.state.WB["nop"]:
            if self.state.WB["wrt_enable"]:
                self.myRF.writeRF(self.state.WB["Wrt_reg_addr"], self.state.WB["Wrt_data"])

        # --------------------- MEM stage --------------------
        if not self.state.MEM["nop"]:
            self.nextState.WB["nop"] = False
            self.nextState.WB["Wrt_data"] = (
                self.ext_dmem.readInstr(self.state.MEM["ALUresult"])
                if self.state.MEM["rd_mem"]
                else self.state.MEM["ALUresult"]
            )
            self.nextState.WB["Wrt_reg_addr"] = self.state.MEM["Wrt_reg_addr"]
            self.nextState.WB["wrt_enable"] = self.state.MEM["wrt_enable"]
        else:
            self.nextState.WB["nop"] = True

        # --------------------- EX stage ---------------------
        if not self.state.EX["nop"]:
            self.nextState.MEM["nop"] = False
            if self.state.EX["alu_op"] == "ADD":
                result = self.state.EX["Read_data1"] + self.state.EX["Read_data2"]
            elif self.state.EX["alu_op"] == "SUB":
                result = self.state.EX["Read_data1"] - self.state.EX["Read_data2"]
            elif self.state.EX["alu_op"] == "AND":
                result = self.state.EX["Read_data1"] & self.state.EX["Read_data2"]
            elif self.state.EX["alu_op"] == "OR":
                result = self.state.EX["Read_data1"] | self.state.EX["Read_data2"]
            else:
                result = 0  # Default for unsupported operations

            self.nextState.MEM["ALUresult"] = result
            self.nextState.MEM["Wrt_reg_addr"] = self.state.EX["Wrt_reg_addr"]
            self.nextState.MEM["rd_mem"] = self.state.EX["rd_mem"]
            self.nextState.MEM["wrt_mem"] = self.state.EX["wrt_mem"]
            self.nextState.MEM["wrt_enable"] = self.state.EX["wrt_enable"]
        else:
            self.nextState.MEM["nop"] = True

        # --------------------- ID stage ---------------------
        if not self.state.ID["nop"]:
            self.nextState.EX["nop"] = False
            instr = self.state.ID["Instr"]
            if instr == 0xFFFFFFFF:  
                print("HALT instruction encountered. Stopping execution.")
                self.state.IF["nop"] = True
                self.state.ID["nop"] = True
                self.state.EX["nop"] = True
                self.state.MEM["nop"] = True
                self.state.WB["nop"] = True
                self.halted = True
                return
            opcode = instr & 0x7F
            funct3 = (instr >> 12) & 0x07
            rs1 = (instr >> 15) & 0x1F
            rs2 = (instr >> 20) & 0x1F
            rd = (instr >> 7) & 0x1F

            self.nextState.EX["Read_data1"] = self.myRF.readRF(rs1)
            self.nextState.EX["Read_data2"] = self.myRF.readRF(rs2)
            self.nextState.EX["Wrt_reg_addr"] = rd

            if opcode == 0x33:  # R-type
                self.nextState.EX["alu_op"] = "ADD" if funct3 == 0x0 else "SUB"
            elif opcode == 0x13:  # I-type
                self.nextState.EX["alu_op"] = "ADD"
                imm = instr >> 20
                self.nextState.EX["Imm"] = imm

        else:
            self.nextState.EX["nop"] = True

        # --------------------- IF stage ---------------------
        if not self.state.IF["nop"]:
            if self.state.IF["PC"] >= len(self.ext_imem.IMem):
                print(f"PC {self.state.IF['PC']} out of bounds. Stopping execution.")
                self.state.IF["nop"] = True
                self.state.ID["nop"] = True
                self.state.EX["nop"] = True
                self.state.MEM["nop"] = True
                self.state.WB["nop"] = True
                self.halted = True
                return

            self.nextState.ID["nop"] = False
            self.nextState.ID["Instr"] = self.ext_imem.readInstr(self.state.IF["PC"])
            self.nextState.IF["PC"] = self.state.IF["PC"] + 4
        else:
            self.nextState.ID["nop"] = True

        
        if self.state.IF["nop"] and self.state.ID["nop"] and self.state.EX["nop"] and self.state.MEM["nop"] and self.state.WB["nop"]:
            print("All pipeline stages are no-op. Halting execution.")
            self.halted = True

        
        self.state = self.nextState

        
        self.myRF.outputRF(self.cycle)
        self.printState(self.nextState, self.cycle)
        self.cycle += 1


    def printState(self, state, cycle):
        printstate = ["-"*70 + "\n", f"State after executing cycle: {cycle}\n"]
        printstate.extend([f"IF.{k}: {v}\n" for k, v in state.IF.items()])
        printstate.extend([f"ID.{k}: {v}\n" for k, v in state.ID.items()])
        printstate.extend([f"EX.{k}: {v}\n" for k, v in state.EX.items()])
        printstate.extend([f"MEM.{k}: {v}\n" for k, v in state.MEM.items()])
        printstate.extend([f"WB.{k}: {v}\n" for k, v in state.WB.items()])  # 修正处

        with open(self.opFilePath, "a" if cycle > 0 else "w") as wf:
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

    fsCore = FiveStageCore(ioDir, imem, dmem_fs)

    while not fsCore.halted:
        fsCore.step()
    # dump SS and FS data mem.
    dmem_ss.outputDataMem()
    dmem_fs.outputDataMem()