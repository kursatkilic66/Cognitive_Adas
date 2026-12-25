;;; ACT-R model of a driver who judges gaps in traffic.
;;;
;;; Buffers
;;;   imaginal   the current situation (four symbolic cues)
;;;   goal       control state: which gap is being judged
;;;   retrieval  a fact: is a gap of this size safe at this speed?
;;;   manual     the response key: g = go, w = wait, c = change lane
;;;
;;; If nobody is close, one production answers. Otherwise the model deliberates: it
;;; retrieves a fact about the first gap and, if needed, a fact about the second one.
;;; With practice, production compilation builds the facts into situation-specific rules.
;;;
;;; "Nobody close" is an empty slot (nil), so that a variable such as =gap only matches a
;;; real gap. The rules avoid negated tests: ACT-R does not compile rules that have them.
;;;
;;; The same rules serve the intersection and the roundabout (stream = crossing). The
;;; highway has its own rules (stream = lane) but shares the facts about following.

(clear-all)

(defvar *learning* t)               ; t = learning on, nil = learning off
(defvar *run-seed* 0)               ; ACT-R gets this value + 1, it rejects 0
(defvar *prior-uses* 10)            ; PRIOR_FACT_USES in env/knowledge.py
(defvar *prior-age* 1000.0)         ; PRIOR_FACT_AGE_S in env/knowledge.py
(defvar *extra-parameters* nil)     ; only used by the sensitivity analysis

(defparameter *facts-file*
  (merge-pathnames "generated/facts.lisp" *load-truename*))

(define-model driver

  ;; Noise is on in both conditions, so learning and variability are not confounded.
  (sgp-fct (list :v nil :seed (list (1+ *run-seed*) 0)
                 :esc t :ans 0.25 :egs 0.5 :lf 0.5 :rt -2
                 :bll (if *learning* 0.5 nil)
                 :ul *learning*
                 :epl *learning*
                 :alpha 0.2))
  (when *extra-parameters* (sgp-fct *extra-parameters*))

  (chunk-type driving-task state)
  (chunk-type situation stream ahead side speed)
  (chunk-type gap-fact relation gap speed result)

  (define-chunks start judging-lane judging-side-lane judging-crossing judging-ahead done
                 lane crossing long medium short slow fast
                 follow cross change safe unsafe)

  (load *facts-file*)

  ;; Facts were practised before the session. With learning off, activation is
  ;; fixed at the value it has at the start of a learning-on session.
  (if *learning*
      (set-all-base-levels *prior-uses* (- *prior-age*))
    (set-all-base-levels (- (log (/ *prior-uses* 0.5)) (* 0.5 (log *prior-age*)))))

  ;;; Nobody close: one step, no retrieval

  (p open-lane
     =goal>
       isa        driving-task
       state      start
     =imaginal>
       isa        situation
       stream     lane
       ahead      nil
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "g")

  (p open-crossing
     =goal>
       isa        driving-task
       state      start
     =imaginal>
       isa        situation
       stream     crossing
       ahead      nil
       side       nil
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "g")

  ;;; Highway: judge the gap ahead, then the gap in the neighbouring lane

  (p judge-lane
     =goal>
       isa        driving-task
       state      start
     =imaginal>
       isa        situation
       stream     lane
       ahead      =gap
       speed      =speed
     ?retrieval>
       state      free
   ==>
     =imaginal>
     =goal>
       state      judging-lane
     +retrieval>
       isa        gap-fact
       relation   follow
       gap        =gap
       speed      =speed)

  (p lane-safe-go
     =goal>
       isa        driving-task
       state      judging-lane
     =retrieval>
       isa        gap-fact
       relation   follow
       result     safe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "g")

  (p side-lane-free-change
     =goal>
       isa        driving-task
       state      judging-lane
     =imaginal>
       isa        situation
       side       nil
     =retrieval>
       isa        gap-fact
       relation   follow
       result     unsafe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "c")

  (p judge-side-lane
     =goal>
       isa        driving-task
       state      judging-lane
     =imaginal>
       isa        situation
       side       =gap
       speed      =speed
     =retrieval>
       isa        gap-fact
       relation   follow
       result     unsafe
     ?retrieval>
       state      free
   ==>
     =imaginal>
     =goal>
       state      judging-side-lane
     +retrieval>
       isa        gap-fact
       relation   change
       gap        =gap
       speed      =speed)

  (p side-lane-safe-change
     =goal>
       isa        driving-task
       state      judging-side-lane
     =retrieval>
       isa        gap-fact
       relation   change
       result     safe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "c")

  (p side-lane-unsafe-wait
     =goal>
       isa        driving-task
       state      judging-side-lane
     =retrieval>
       isa        gap-fact
       relation   change
       result     unsafe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "w")

  ;;; Intersection and roundabout: judge the crossing traffic, then the gap ahead

  (p judge-crossing
     =goal>
       isa        driving-task
       state      start
     =imaginal>
       isa        situation
       stream     crossing
       side       =gap
       speed      =speed
     ?retrieval>
       state      free
   ==>
     =imaginal>
     =goal>
       state      judging-crossing
     +retrieval>
       isa        gap-fact
       relation   cross
       gap        =gap
       speed      =speed)

  (p crossing-unsafe-wait
     =goal>
       isa        driving-task
       state      judging-crossing
     =retrieval>
       isa        gap-fact
       relation   cross
       result     unsafe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "w")

  (p crossing-safe-go
     =goal>
       isa        driving-task
       state      judging-crossing
     =imaginal>
       isa        situation
       ahead      nil
     =retrieval>
       isa        gap-fact
       relation   cross
       result     safe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "g")

  (p crossing-safe-judge-ahead
     =goal>
       isa        driving-task
       state      judging-crossing
     =imaginal>
       isa        situation
       ahead      =gap
       speed      =speed
     =retrieval>
       isa        gap-fact
       relation   cross
       result     safe
     ?retrieval>
       state      free
   ==>
     =imaginal>
     =goal>
       state      judging-ahead
     +retrieval>
       isa        gap-fact
       relation   follow
       gap        =gap
       speed      =speed)

  (p judge-ahead
     =goal>
       isa        driving-task
       state      start
     =imaginal>
       isa        situation
       stream     crossing
       side       nil
       ahead      =gap
       speed      =speed
     ?retrieval>
       state      free
   ==>
     =imaginal>
     =goal>
       state      judging-ahead
     +retrieval>
       isa        gap-fact
       relation   follow
       gap        =gap
       speed      =speed)

  (p ahead-safe-go
     =goal>
       isa        driving-task
       state      judging-ahead
     =retrieval>
       isa        gap-fact
       relation   follow
       result     safe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "g")

  (p ahead-unsafe-wait
     =goal>
       isa        driving-task
       state      judging-ahead
     =retrieval>
       isa        gap-fact
       relation   follow
       result     unsafe
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "w")

  ;;; A fact could not be recalled: wait, the safe default

  (p fact-forgotten-wait
     =goal>
       isa        driving-task
     - state      start
     - state      done
     ?retrieval>
       buffer     failure
     ?manual>
       state      free
   ==>
     =goal>
       state      done
     +manual>
       cmd        press-key
       key        "w"))
