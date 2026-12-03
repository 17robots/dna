; DNA baseline highlighting for DCF (.dcf and .schema.dcf); no host predicates.
(schema_directive) @keyword.directive
(doc_comment) @comment
(comment) @comment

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

(schema_rule
  key: (key_segment) @variable.other.member)
(schema_rule
  optional: "?" @operator)
(member
  key: (dotted_key) @variable.other.member)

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

["=" ":" "|"] @operator
