import * as Blockly from 'blockly';

let registered = false;

export function registerCustomBlocks(): void {
  if (registered) return;
  registered = true;

  Blockly.defineBlocksWithJsonArray([
    // Events
    {
      type: 'program_start',
      message0: 'on start',
      nextStatement: null,
      style: 'events_blocks',
      tooltip: 'Entry point of your visual program.',
      hat: 'cap',
    },

    // Variables
    {
      type: 'var_set',
      message0: 'set %1 to %2',
      args0: [
        { type: 'field_input', name: 'NAME', text: 'x' },
        { type: 'input_value', name: 'VALUE', check: null },
      ],
      previousStatement: null,
      nextStatement: null,
      style: 'variables_blocks',
      tooltip: 'Assign a value to a variable.',
    },
    {
      type: 'var_get',
      message0: '%1',
      args0: [{ type: 'field_input', name: 'NAME', text: 'x' }],
      output: null,
      style: 'variables_blocks',
      tooltip: 'Read the current value of a variable.',
    },

    // Values & Literals
    {
      type: 'literal_number',
      message0: '%1',
      args0: [{ type: 'field_number', name: 'VALUE', value: 0 }],
      output: null,
      style: 'math_blocks',
      tooltip: 'Number literal.',
    },
    {
      type: 'literal_string',
      message0: '"%1"',
      args0: [{ type: 'field_input', name: 'VALUE', text: 'hello' }],
      output: null,
      style: 'math_blocks',
      tooltip: 'Text string literal.',
    },
    {
      type: 'literal_boolean',
      message0: '%1',
      args0: [
        {
          type: 'field_dropdown',
          name: 'VALUE',
          options: [
            ['true', 'TRUE'],
            ['false', 'FALSE'],
          ],
        },
      ],
      output: null,
      style: 'logic_blocks',
      tooltip: 'Boolean literal (true or false).',
    },

    // Math
    {
      type: 'math_binary',
      message0: '%1 %2 %3',
      args0: [
        { type: 'input_value', name: 'A', check: null },
        {
          type: 'field_dropdown',
          name: 'OP',
          options: [
            ['+', 'ADD'],
            ['-', 'SUB'],
            ['×', 'MUL'],
            ['÷', 'DIV'],
            ['%', 'MOD'],
          ],
        },
        { type: 'input_value', name: 'B', check: null },
      ],
      inputsInline: true,
      output: null,
      style: 'math_blocks',
      tooltip: 'Arithmetic operation (or string concatenation with +).',
    },

    // Logic & Comparison
    {
      type: 'compare_binary',
      message0: '%1 %2 %3',
      args0: [
        { type: 'input_value', name: 'A', check: null },
        {
          type: 'field_dropdown',
          name: 'OP',
          options: [
            ['=', 'EQ'],
            ['≠', 'NEQ'],
            ['<', 'LT'],
            ['≤', 'LTE'],
            ['>', 'GT'],
            ['≥', 'GTE'],
          ],
        },
        { type: 'input_value', name: 'B', check: null },
      ],
      inputsInline: true,
      output: null,
      style: 'logic_blocks',
      tooltip: 'Compare two values and return a boolean.',
    },
    {
      type: 'logic_binary',
      message0: '%1 %2 %3',
      args0: [
        { type: 'input_value', name: 'A', check: null },
        {
          type: 'field_dropdown',
          name: 'OP',
          options: [
            ['and', 'AND'],
            ['or', 'OR'],
          ],
        },
        { type: 'input_value', name: 'B', check: null },
      ],
      inputsInline: true,
      output: null,
      style: 'logic_blocks',
      tooltip: 'Combine two booleans with AND or OR.',
    },
    {
      type: 'logic_not',
      message0: 'not %1',
      args0: [{ type: 'input_value', name: 'BOOL', check: null }],
      output: null,
      style: 'logic_blocks',
      tooltip: 'Negate a boolean value.',
    },

    // Control Flow
    {
      type: 'control_if',
      message0: 'if %1 then %2',
      args0: [
        { type: 'input_value', name: 'COND', check: null },
        { type: 'input_statement', name: 'DO' },
      ],
      previousStatement: null,
      nextStatement: null,
      style: 'control_blocks',
      tooltip: 'Run blocks if condition is true.',
    },
    {
      type: 'control_if_else',
      message0: 'if %1 then %2 else %3',
      args0: [
        { type: 'input_value', name: 'COND', check: null },
        { type: 'input_statement', name: 'DO' },
        { type: 'input_statement', name: 'ELSE' },
      ],
      previousStatement: null,
      nextStatement: null,
      style: 'control_blocks',
      tooltip: 'Branch between two block sequences.',
    },
    {
      type: 'control_while',
      message0: 'while %1 do %2',
      args0: [
        { type: 'input_value', name: 'COND', check: null },
        { type: 'input_statement', name: 'DO' },
      ],
      previousStatement: null,
      nextStatement: null,
      style: 'control_blocks',
      tooltip: 'Repeat while condition stays true.',
    },
    {
      type: 'control_repeat',
      message0: 'repeat %1 times %2',
      args0: [
        { type: 'input_value', name: 'TIMES', check: null },
        { type: 'input_statement', name: 'DO' },
      ],
      previousStatement: null,
      nextStatement: null,
      style: 'control_blocks',
      tooltip: 'Repeat a block sequence N times.',
    },

    // Output
    {
      type: 'io_print',
      message0: 'print %1',
      args0: [{ type: 'input_value', name: 'VALUE', check: null }],
      previousStatement: null,
      nextStatement: null,
      style: 'output_blocks',
      tooltip: 'Print a value to the output console.',
    },
  ]);
}
