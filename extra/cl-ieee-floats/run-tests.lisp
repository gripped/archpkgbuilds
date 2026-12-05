(require "asdf")

(push (uiop/os:getcwd) asdf:*central-registry*)

(asdf:load-system "ieee-floats/tests")
(asdf:load-system "fiveam")

(uiop:quit (if (fiveam:run! :ieee-floats) 0 1))

