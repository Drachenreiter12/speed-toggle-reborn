data:extend({
  {
    type = "double-setting",
    name = "cstr-speed-level-1",
    setting_type = "runtime-per-user",
    default_value = 1.0,
    minimum_value = 0.1,
    maximum_value = 20.0,
    order = "a"
  },
  {
    type = "double-setting",
    name = "cstr-speed-level-2",
    setting_type = "runtime-per-user",
    default_value = 2.0,
    minimum_value = 0.1,
    maximum_value = 20.0,
    order = "b"
  },
  {
    type = "double-setting",
    name = "cstr-speed-level-3",
    setting_type = "runtime-per-user",
    default_value = 5.0,
    minimum_value = 0.1,
    maximum_value = 20.0,
    order = "c"
  },
  {
    type = "string-setting",
    name = "cstr-notification-style",
    setting_type = "runtime-per-user",
    default_value = "chat",
    allowed_values = {"chat", "flying-text", "none"},
    order = "d"
  }
})
