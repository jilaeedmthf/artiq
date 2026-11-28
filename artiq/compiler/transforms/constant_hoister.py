"""
:class:`ConstantHoister` is a code motion transform:
it moves any invariant loads to the earliest point where
they may be executed.
"""

from collections import deque

from .. import types, ir

class ConstantHoister:
    def process(self, functions):
        for func in functions:
            self.process_function(func)

    def process_function(self, func):
        entry = func.entry()
        # The worklist is processed in program order, not in the order of a set of
        # instructions (which hash by identity, so that order follows memory addresses
        # and the hoisted loads' order in the entry block would vary from run to run).
        order = {insn: index for index, insn in enumerate(func.instructions())}
        worklist = deque(order)
        queued = set(order)
        moved = set()
        while len(worklist) > 0:
            insn = worklist.popleft()
            queued.remove(insn)

            if (isinstance(insn, ir.GetAttr) and insn not in moved and
                    types.is_instance(insn.object().type) and
                    insn.attr in insn.object().type.constant_attributes):
                has_variant_operands = False
                index_in_entry = 0
                for operand in insn.operands:
                    if isinstance(operand, ir.Argument):
                        pass
                    elif isinstance(operand, ir.Instruction) and operand.basic_block == entry:
                        index_in_entry = entry.index(operand) + 1
                    else:
                        has_variant_operands = True
                        break

                if has_variant_operands:
                    continue

                insn.remove_from_parent()
                entry.instructions.insert(index_in_entry, insn)
                moved.add(insn)

                for use in sorted(insn.uses, key=lambda use: order.get(use, len(order))):
                    if use not in queued:
                        worklist.append(use)
                        queued.add(use)
