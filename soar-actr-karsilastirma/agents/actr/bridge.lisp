;;; Connects the driver model to Python over standard input and output.
;;;
;;; Python writes one Lisp form per line. Each call answers with one line that
;;; starts with "@@ " and holds a JSON value. Everything else is ACT-R output.

(defvar *learning* t)           ; set by Python before the model is loaded
(defvar *key* nil)              ; response of the current trial
(defvar *key-time* nil)         ; ms
(defvar *fired* nil)            ; (production . time in ms), newest first
(defvar *requests* nil)         ; start times of retrievals, newest first
(defvar *retrievals* nil)       ; (chunk-or-nil start end), newest first
(defvar *trial-start* 0)
(defvar *initial-productions* nil)

(defun json-string (value)
  (with-output-to-string (out)
    (write-char #\" out)
    (loop for char across (princ-to-string value)
          do (case char
               (#\" (write-string "\\\"" out))
               (#\\ (write-string "\\\\" out))
               (#\Newline (write-string "\\n" out))
               (t (write-char char out))))
    (write-char #\" out)))

(defun reply (control &rest arguments)
  (format t "~&@@ ~?~%" control arguments)
  (finish-output))

;;; Observation hooks: they record what the model does and change nothing.

(defun note-key (model key)
  (declare (ignore model))
  (setf *key* key *key-time* (mp-time-ms)))

(defun note-production (production)
  (push (cons production (mp-time-ms)) *fired*)
  nil)

(defun note-request (request)
  (declare (ignore request))
  (push (mp-time-ms) *requests*)
  nil)

(defun note-retrieved (chunk)
  (push (list chunk (first *requests*) (mp-time-ms)) *retrievals*)
  nil)

(defun compiled-productions ()
  (set-difference (all-productions) *initial-productions*))

(defun start-model (model-file)
  (load model-file)
  (add-act-r-command "note-key" 'note-key "Record the response key")
  (monitor-act-r-command "output-key" "note-key")
  (sgp-fct (list :cycle-hook 'note-production
                 :retrieval-request-hook 'note-request
                 :retrieved-chunk-hook 'note-retrieved))
  (install-device '("motor" "keyboard"))
  (setf *initial-productions* (all-productions))
  (reply "{\"version\": ~a, \"lisp\": ~a, \"parameters\": {~{~a: ~a~^, ~}}}"
         (json-string *actr-version-string*)
         (json-string (lisp-implementation-version))
         (loop for name in '(:esc :bll :ul :epl :alpha :ans :egs :lf :rt :iu :nu :tt :ol :dat)
               collect (json-string (string-downcase name))
               collect (json-string (first (no-output (sgp-fct (list name))))))))

(defun decide (cues)
  (setf *key* nil *key-time* nil *fired* nil *requests* nil *retrievals* nil)
  (set-buffer-chunk 'imaginal (first (define-chunks-fct (list (list* 'isa 'situation cues)))))
  (goal-focus-fct (first (define-chunks-fct '((isa driving-task state start)))))
  (setf *trial-start* (mp-time-ms))
  (run-until-condition (lambda (time) (declare (ignore time)) *key*))
  (reply "{\"key\": ~a, \"time_ms\": ~a, \"learned_total\": ~d, ~
           \"productions\": [~{[~a, ~d]~^, ~}], \"retrievals\": [~{[~a, ~d]~^, ~}]}"
         (if *key* (json-string *key*) "null")
         (if *key-time* (- *key-time* *trial-start*) "null")
         (length (compiled-productions))
         (loop for (name . time) in (reverse *fired*)
               collect (json-string (string-downcase name))
               collect (- time *trial-start*))
         (loop for (chunk start end) in (reverse *retrievals*)
               collect (if chunk
                           (json-string (string-downcase chunk))
                         "null")
               collect (- end start))))

(defun feedback (reward)
  (when *learning* (trigger-reward reward))
  (reply "true"))

(defun rest-for (seconds)
  "Let model time pass, so that unused facts are forgotten."
  (run-full-time seconds)
  (reply "true"))

(defun rule-text (name)
  (string-downcase (printed-production-text name)))

(defun learned-rules ()
  "Name, utility and text of every compiled production."
  (reply "[~{~a~^, ~}]"
         (loop for name in (sort (copy-list (compiled-productions)) 'string<)
               collect (format nil "{\"name\": ~a, \"utility\": ~,3f, \"text\": ~a}"
                               (json-string (string-downcase name))
                               (caar (no-output (spp-fct (list name :u))))
                               (json-string (rule-text name))))))

(defun serve ()
  (loop for form = (read *standard-input* nil :eof)
        until (eq form :eof)
        do (handler-case (eval form)
             (error (condition)
               (reply "{\"error\": ~a}" (json-string (format nil "~a" condition)))))))
