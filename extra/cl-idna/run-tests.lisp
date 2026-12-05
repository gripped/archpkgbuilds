(require "asdf")

(push (uiop/os:getcwd) asdf:*central-registry*)

(asdf:load-system "idna")

(uiop:quit (if (asdf:test-system "idna") 0 1))
