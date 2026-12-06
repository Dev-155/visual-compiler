import type * as Blockly from 'blockly';

export const TOOLBOX_CONFIG: Blockly.utils.toolbox.ToolboxDefinition = {
  kind: 'categoryToolbox',
  contents: [
    {
      kind: 'category',
      name: 'Events',
      categorystyle: 'events_category',
      contents: [{ kind: 'block', type: 'program_start' }],
    },
    {
      kind: 'category',
      name: 'Variables',
      categorystyle: 'variables_category',
      contents: [
        {
          kind: 'block',
          type: 'var_set',
          fields: { NAME: 'x' },
          inputs: {
            VALUE: {
              shadow: { type: 'literal_number', fields: { VALUE: 0 } },
            },
          },
        },
        {
          kind: 'block',
          type: 'var_get',
          fields: { NAME: 'x' },
        },
      ],
    },
    {
      kind: 'category',
      name: 'Math & Values',
      categorystyle: 'math_category',
      contents: [
        { kind: 'block', type: 'literal_number', fields: { VALUE: 1 } },
        { kind: 'block', type: 'literal_string', fields: { VALUE: 'hello' } },
        {
          kind: 'block',
          type: 'math_binary',
          fields: { OP: 'ADD' },
          inputs: {
            A: { shadow: { type: 'literal_number', fields: { VALUE: 1 } } },
            B: { shadow: { type: 'literal_number', fields: { VALUE: 2 } } },
          },
        },
      ],
    },
    {
      kind: 'category',
      name: 'Logic',
      categorystyle: 'logic_category',
      contents: [
        { kind: 'block', type: 'literal_boolean', fields: { VALUE: 'TRUE' } },
        {
          kind: 'block',
          type: 'compare_binary',
          fields: { OP: 'EQ' },
          inputs: {
            A: { shadow: { type: 'literal_number', fields: { VALUE: 0 } } },
            B: { shadow: { type: 'literal_number', fields: { VALUE: 0 } } },
          },
        },
        {
          kind: 'block',
          type: 'logic_binary',
          fields: { OP: 'AND' },
          inputs: {
            A: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
            B: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
          },
        },
        {
          kind: 'block',
          type: 'logic_not',
          inputs: {
            BOOL: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
          },
        },
      ],
    },
    {
      kind: 'category',
      name: 'Control',
      categorystyle: 'control_category',
      contents: [
        {
          kind: 'block',
          type: 'control_if',
          inputs: {
            COND: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
          },
        },
        {
          kind: 'block',
          type: 'control_if_else',
          inputs: {
            COND: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
          },
        },
        {
          kind: 'block',
          type: 'control_while',
          inputs: {
            COND: { shadow: { type: 'literal_boolean', fields: { VALUE: 'TRUE' } } },
          },
        },
        {
          kind: 'block',
          type: 'control_repeat',
          inputs: {
            TIMES: { shadow: { type: 'literal_number', fields: { VALUE: 5 } } },
          },
        },
      ],
    },
    {
      kind: 'category',
      name: 'Output',
      categorystyle: 'output_category',
      contents: [
        {
          kind: 'block',
          type: 'io_print',
          inputs: {
            VALUE: { shadow: { type: 'literal_string', fields: { VALUE: 'Hello!' } } },
          },
        },
      ],
    },
  ],
};
