export interface ExampleProgram {
  id: string;
  name: string;
  description: string;
  workspace: Record<string, unknown>;
}

export const EXAMPLE_PROGRAMS: ExampleProgram[] = [
  {
    id: 'hello_math',
    name: 'Hello & Math',
    description: 'Variables, arithmetic, string concatenation, and print output.',
    workspace: {
      blocks: {
        languageVersion: 0,
        blocks: [
          {
            type: 'program_start',
            id: 'start_hello',
            x: 40,
            y: 30,
            next: {
              block: {
                type: 'var_set',
                id: 'set_greeting',
                fields: { NAME: 'greeting' },
                inputs: {
                  VALUE: {
                    block: {
                      type: 'math_binary',
                      id: 'concat_hello',
                      fields: { OP: 'ADD' },
                      inputs: {
                        A: { shadow: { type: 'literal_string', id: 's_a', fields: { VALUE: 'Hello, ' } } },
                        B: { shadow: { type: 'literal_string', id: 's_b', fields: { VALUE: 'Compiler!' } } },
                      },
                    },
                  },
                },
                next: {
                  block: {
                    type: 'io_print',
                    id: 'print_greeting',
                    inputs: {
                      VALUE: {
                        block: { type: 'var_get', id: 'get_greeting', fields: { NAME: 'greeting' } },
                      },
                    },
                    next: {
                      block: {
                        type: 'var_set',
                        id: 'set_result',
                        fields: { NAME: 'result' },
                        inputs: {
                          VALUE: {
                            block: {
                              type: 'math_binary',
                              id: 'mul_expr',
                              fields: { OP: 'MUL' },
                              inputs: {
                                A: { shadow: { type: 'literal_number', id: 'n_6', fields: { VALUE: 6 } } },
                                B: { shadow: { type: 'literal_number', id: 'n_7', fields: { VALUE: 7 } } },
                              },
                            },
                          },
                        },
                        next: {
                          block: {
                            type: 'io_print',
                            id: 'print_result',
                            inputs: {
                              VALUE: {
                                block: { type: 'var_get', id: 'get_result', fields: { NAME: 'result' } },
                              },
                            },
                          },
                        },
                      },
                    },
                  },
                },
              },
            },
          },
        ],
      },
    },
  },
  {
    id: 'countdown',
    name: 'Countdown (While Loop)',
    description: 'Counts down from 5 to 1 and prints Liftoff!',
    workspace: {
      blocks: {
        languageVersion: 0,
        blocks: [
          {
            type: 'program_start',
            id: 'start_cd',
            x: 40,
            y: 30,
            next: {
              block: {
                type: 'var_set',
                id: 'set_n',
                fields: { NAME: 'n' },
                inputs: {
                  VALUE: { shadow: { type: 'literal_number', id: 'cd_5', fields: { VALUE: 5 } } },
                },
                next: {
                  block: {
                    type: 'control_while',
                    id: 'while_cd',
                    inputs: {
                      COND: {
                        block: {
                          type: 'compare_binary',
                          id: 'cmp_cd',
                          fields: { OP: 'GT' },
                          inputs: {
                            A: { block: { type: 'var_get', id: 'get_n1', fields: { NAME: 'n' } } },
                            B: { shadow: { type: 'literal_number', id: 'cd_0', fields: { VALUE: 0 } } },
                          },
                        },
                      },
                      DO: {
                        block: {
                          type: 'io_print',
                          id: 'print_n',
                          inputs: {
                            VALUE: { block: { type: 'var_get', id: 'get_n2', fields: { NAME: 'n' } } },
                          },
                          next: {
                            block: {
                              type: 'var_set',
                              id: 'dec_n',
                              fields: { NAME: 'n' },
                              inputs: {
                                VALUE: {
                                  block: {
                                    type: 'math_binary',
                                    id: 'sub_n',
                                    fields: { OP: 'SUB' },
                                    inputs: {
                                      A: { block: { type: 'var_get', id: 'get_n3', fields: { NAME: 'n' } } },
                                      B: { shadow: { type: 'literal_number', id: 'cd_1', fields: { VALUE: 1 } } },
                                    },
                                  },
                                },
                              },
                            },
                          },
                        },
                      },
                    },
                    next: {
                      block: {
                        type: 'io_print',
                        id: 'print_liftoff',
                        inputs: {
                          VALUE: { shadow: { type: 'literal_string', id: 's_lift', fields: { VALUE: 'Liftoff!' } } },
                        },
                      },
                    },
                  },
                },
              },
            },
          },
        ],
      },
    },
  },
  {
    id: 'fibonacci',
    name: 'Fibonacci (Repeat Loop)',
    description: 'Prints the first 8 Fibonacci numbers using a repeat loop.',
    workspace: {
      blocks: {
        languageVersion: 0,
        blocks: [
          {
            type: 'program_start',
            id: 'start_fib',
            x: 40,
            y: 30,
            next: {
              block: {
                type: 'var_set',
                id: 'set_a',
                fields: { NAME: 'a' },
                inputs: {
                  VALUE: { shadow: { type: 'literal_number', id: 'fib_0', fields: { VALUE: 0 } } },
                },
                next: {
                  block: {
                    type: 'var_set',
                    id: 'set_b',
                    fields: { NAME: 'b' },
                    inputs: {
                      VALUE: { shadow: { type: 'literal_number', id: 'fib_1', fields: { VALUE: 1 } } },
                    },
                    next: {
                      block: {
                        type: 'control_repeat',
                        id: 'rep_fib',
                        inputs: {
                          TIMES: { shadow: { type: 'literal_number', id: 'fib_8', fields: { VALUE: 8 } } },
                          DO: {
                            block: {
                              type: 'io_print',
                              id: 'print_a',
                              inputs: {
                                VALUE: { block: { type: 'var_get', id: 'get_a1', fields: { NAME: 'a' } } },
                              },
                              next: {
                                block: {
                                  type: 'var_set',
                                  id: 'set_next',
                                  fields: { NAME: 'next' },
                                  inputs: {
                                    VALUE: {
                                      block: {
                                        type: 'math_binary',
                                        id: 'add_ab',
                                        fields: { OP: 'ADD' },
                                        inputs: {
                                          A: { block: { type: 'var_get', id: 'get_a2', fields: { NAME: 'a' } } },
                                          B: { block: { type: 'var_get', id: 'get_b1', fields: { NAME: 'b' } } },
                                        },
                                      },
                                    },
                                  },
                                  next: {
                                    block: {
                                      type: 'var_set',
                                      id: 'shift_a',
                                      fields: { NAME: 'a' },
                                      inputs: {
                                        VALUE: { block: { type: 'var_get', id: 'get_b2', fields: { NAME: 'b' } } },
                                      },
                                      next: {
                                        block: {
                                          type: 'var_set',
                                          id: 'shift_b',
                                          fields: { NAME: 'b' },
                                          inputs: {
                                            VALUE: {
                                              block: { type: 'var_get', id: 'get_next', fields: { NAME: 'next' } },
                                            },
                                          },
                                        },
                                      },
                                    },
                                  },
                                },
                              },
                            },
                          },
                        },
                      },
                    },
                  },
                },
              },
            },
          },
        ],
      },
    },
  },
  {
    id: 'even_odd',
    name: 'Even / Odd Classifier',
    description: 'Uses modulo and if/else branching for numbers 1 through 4.',
    workspace: {
      blocks: {
        languageVersion: 0,
        blocks: [
          {
            type: 'program_start',
            id: 'start_eo',
            x: 40,
            y: 30,
            next: {
              block: {
                type: 'var_set',
                id: 'set_i',
                fields: { NAME: 'i' },
                inputs: {
                  VALUE: { shadow: { type: 'literal_number', id: 'eo_1', fields: { VALUE: 1 } } },
                },
                next: {
                  block: {
                    type: 'control_repeat',
                    id: 'rep_eo',
                    inputs: {
                      TIMES: { shadow: { type: 'literal_number', id: 'eo_4', fields: { VALUE: 4 } } },
                      DO: {
                        block: {
                          type: 'control_if_else',
                          id: 'if_eo',
                          inputs: {
                            COND: {
                              block: {
                                type: 'compare_binary',
                                id: 'cmp_mod',
                                fields: { OP: 'EQ' },
                                inputs: {
                                  A: {
                                    block: {
                                      type: 'math_binary',
                                      id: 'mod_2',
                                      fields: { OP: 'MOD' },
                                      inputs: {
                                        A: { block: { type: 'var_get', id: 'get_i1', fields: { NAME: 'i' } } },
                                        B: { shadow: { type: 'literal_number', id: 'eo_2', fields: { VALUE: 2 } } },
                                      },
                                    },
                                  },
                                  B: { shadow: { type: 'literal_number', id: 'eo_0', fields: { VALUE: 0 } } },
                                },
                              },
                            },
                            DO: {
                              block: {
                                type: 'io_print',
                                id: 'print_even',
                                inputs: {
                                  VALUE: { shadow: { type: 'literal_string', id: 's_even', fields: { VALUE: 'even' } } },
                                },
                              },
                            },
                            ELSE: {
                              block: {
                                type: 'io_print',
                                id: 'print_odd',
                                inputs: {
                                  VALUE: { shadow: { type: 'literal_string', id: 's_odd', fields: { VALUE: 'odd' } } },
                                },
                              },
                            },
                          },
                          next: {
                            block: {
                              type: 'var_set',
                              id: 'inc_i',
                              fields: { NAME: 'i' },
                              inputs: {
                                VALUE: {
                                  block: {
                                    type: 'math_binary',
                                    id: 'add_i',
                                    fields: { OP: 'ADD' },
                                    inputs: {
                                      A: { block: { type: 'var_get', id: 'get_i2', fields: { NAME: 'i' } } },
                                      B: { shadow: { type: 'literal_number', id: 'eo_1b', fields: { VALUE: 1 } } },
                                    },
                                  },
                                },
                              },
                            },
                          },
                        },
                      },
                    },
                  },
                },
              },
            },
          },
        ],
      },
    },
  },
  {
    id: 'type_error_demo',
    name: 'Type Error Demo',
    description: 'Intentionally triggers a static semantic error on 10 + "hello".',
    workspace: {
      blocks: {
        languageVersion: 0,
        blocks: [
          {
            type: 'program_start',
            id: 'start_err',
            x: 40,
            y: 30,
            next: {
              block: {
                type: 'io_print',
                id: 'print_err',
                inputs: {
                  VALUE: {
                    block: {
                      type: 'math_binary',
                      id: 'bad_add_block',
                      fields: { OP: 'ADD' },
                      inputs: {
                        A: { shadow: { type: 'literal_number', id: 'err_10', fields: { VALUE: 10 } } },
                        B: { shadow: { type: 'literal_string', id: 'err_str', fields: { VALUE: 'hello' } } },
                      },
                    },
                  },
                },
              },
            },
          },
        ],
      },
    },
  },
];
