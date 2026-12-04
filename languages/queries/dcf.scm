; DNA baseline highlighting for DCF (.dcf and .schema.dcf); no host predicates.
(schema_directive) @keyword.directive
(doc_comment) @comment
(comment) @comment
(block_comment) @comment

(use_statement "use" @keyword)
(extend_statement "extend" @keyword)
(schema_use "use" @keyword)
(value_use "use" @keyword)

(type_alias
  "type" @keyword
  name: (identifier) @type)

(primitive_type) @type.builtin
(type_ref) @type
(schema_map "map" @keyword)

(modifier
  name: ["min" "max" "format"] @keyword)
(modifier
  format: (format_name) @constant)

(boolean) @constant.builtin.boolean
(integer) @constant
(float) @constant
(duration) @constant
(size) @constant

(quoted_string) @string
(raw_string) @string
(block_string) @string
(bare_word) @string
(escape_sequence) @constant

; Keys and table headers (mapped to DNA's palette, matching hcl.scm).
(schema_rule
  key: (key_segment) @function)
(schema_rule
  optional: "?" @operator)
(member
  key: (dotted_key) @function)
(member
  key: (dotted_key) @type
  value: (table))
(key_segment
  (quoted_string) @function)
(member
  key: (dotted_key
    (key_segment
      (quoted_string) @type))
  value: (table))

["=" ":" "|"] @operator
