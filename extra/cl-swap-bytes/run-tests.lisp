(require "asdf")

(push (uiop/os:getcwd) asdf:*central-registry*)

(asdf:load-system "swap-bytes/test")

(uiop:quit (if (asdf:test-system "swap-bytes/test") 0 1))
