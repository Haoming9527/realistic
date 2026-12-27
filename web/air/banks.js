export const banks = `
    // Two channels of smooth 3D noise. The first displaces the billows,
    // the second lifts and folds them and breaks up the moisture field.
    vec2 field(vec3 q) {
      vec3 f = fract(q);
      return textureLod(eddies,(floor(q)+f*f*(3.-2.*f)+.5)/48.,0.).rg - .5;
    }

    // The moving layer only occupies the upper part of the Cycles cloud.
    // The western tongue passes in front of the spur. Behind the spur,
    // a slower bank climbs towards the head of the valley.
    float top(vec3 p, bool rear) {
      if (!rear) return -209. + 99.*smoothstep(108.,228.,-p.x)
                              + .046*(p.y-3490.);
      return -165. + 93.*smoothstep(4130.,4890.,p.y)
                   + 69.*smoothstep(175.,412.,-p.x)
                   + 12.*smoothstep(25.,173.,p.x) - 46.*smoothstep(209.,400.,p.x);
    }

    // The sun and valley maps use the same plan-view grid in metres.
    vec2 cell(vec2 xy) {
      return ((xy-vec2(-680.,3100.))/vec2(2.,5.)+.5)/vec2(681.,381.);
    }

    // Return extinction per metre, distances to the top and base, and
    // the share of the parcel carried up in a moist column.
    // Wind transports the turbulence in world space. The basin confines
    // the moisture and the rock itself interrupts the flow.
    vec4 banks(vec3 p, bool coarse) {
      if (p.z >= 33. || p.y >= 5000.) return vec4(0.);
      bool rear = p.y >= 4040.;
      float h = top(p,rear)-p.z;
      if (h < (rear ? -134. : -90.) || h > (rear ? 251. : 218.)) return vec4(0.);
      float mass;
      if (rear) {
        float start = 4100.+146.*smoothstep(46.,145.,-p.x);
        mass = smoothstep(start,start+223.,p.y)*(1.-smoothstep(4640.,5000.,p.y));
        // The cold pool in mineral.cloud already scatters light below
        // the drifting cap. Fade the extra droplets into that inversion
        // before the rear bank can silhouette a submerged ridge.
        float pool = smoothstep(-284.,-105.,p.x)*(1.-smoothstep(165.,273.,p.x));
        mass *= 1.-pool*(1.-smoothstep(-304.,-238.,p.z));
      } else {
        float front = 3180.+407.*smoothstep(-303.,48.,p.x);
        mass = smoothstep(front,front+227.,p.y)*(1.-smoothstep(3760.,4040.,p.y));
        // Let a little of the western tongue spill in front of the
        // saddle, gradually diluting as it descends into the valley.
        float tongue = smoothstep(202.,301.,-p.x)*(1.-smoothstep(3640.,3930.,p.y));
        float basin = smoothstep(-151.,-55.,p.x)*(1.-smoothstep(76.,242.,p.x));
        float spill = smoothstep(11.,67.,-p.x)*(1.-smoothstep(178.,277.,-p.x));
        float fore = smoothstep(3160.,3330.,p.y)*(1.-smoothstep(3560.,3890.,p.y));
        mass = mass*(tongue+basin)+.65*spill*fore;
      }
      if (mass <= 0.) return vec4(0.);
      mass *= 1.-smoothstep(-6.,33.,p.z);

      vec3 wind = rear ? vec3(2.45,.36,.13) : vec3(4.15,.67,.19);
      vec3 q = p - time*wind;
      // The lower sheet touches the spur first. Lift separate parcels
      // at different depths instead of turning the entire front in unison.
      float spill = rear ? 0. : smoothstep(72.,223.,-p.x);
      vec3 parcel = q;
      if (spill > 0.) {
        vec2 eddy = field(vec3(q.x+.24*q.y,q.y-.18*q.x,q.z)/vec3(63.,84.,51.));
        q.xz += spill*vec2(12.,-16.)*eddy.yx;
        h += spill*(32.*eddy.x+10.*eddy.y);
        mass *= 1.+spill*(.83*eddy.y-.16);
      }
      q.x += .06*q.z;
      q /= rear ? vec3(105.,156.,43.) : vec3(81.,160.,46.);
      vec2 swell = field(q);
      q.xz += (1.-.63*spill)*vec2(.52,-.72)*swell.yx;
      q.z -= .004*time;
      vec3 v = vec3(q.x+.31*q.y,q.y-.31*q.x,q.z);
      vec2 roll = field(2.17*v+vec3(3.,.54*swell.y,0.));
      float wet = .74*swell.y + .61*roll.y;

      // The inversion traps moisture in the deepest part of the pass.
      // As the incoming air lifts, the saturated layer thickens. The
      // fragments on its shoulders evaporate from below.
      float bank = 0.;
      float fold = 0.;
      float core = 0.;
      if (rear) {
        // Parcels collect on a shelf before they rise. Carry the
        // entire crest and its underside with this slow updraft.
        vec2 liftCell = field(vec3(parcel.x-.29*parcel.y,
                             parcel.y+.29*parcel.x,136.)/vec3(126.,142.,110.));
        float updraft = smoothstep(-.29,.34,liftCell.x+.24*liftCell.y);
        h += 51.*updraft-24.;
        mass *= .71+.58*updraft;
        float seat = p.x + 47.*swell.y - .12*(p.y-4390.);
        bank = smoothstep(-265.,-96.,seat)*(1.-smoothstep(118.,305.,seat))
            *smoothstep(4100.,4240.,p.y)*(1.-smoothstep(4460.,4740.,p.y));
        core = smoothstep(.09,.98,updraft+.42*swell.y+.31*liftCell.y);
      } else {
        // Wind pushes a sloping sheet over the saddle. The rolls are
        // longer across the pass than along it, with their feet trailing
        // the crests. Dry downcurrents open gaps between the rolls.
        fold = (1.-smoothstep(128.,207.,abs(p.x)))*smoothstep(3460.,3700.,p.y)
            * (1.-smoothstep(3780.,3980.,p.y));
        if (fold > 0.) {
          vec2 current = field(vec3(parcel.x+.33*parcel.y,parcel.y-.27*parcel.x,
                                   parcel.z+.10*parcel.x)/vec3(145.,95.,180.));
          core = smoothstep(-.165,.32,current.x+.57*current.y+.28*swell.y);
          // The low tongue curving around the near saddle lies in front
          // of the higher, brighter bank. Its lee dips into the cold pool.
          vec2 tongue = vec2((p.x-52.-.38*(p.y-3760.)+39.*current.y)/85.,
                              (p.y-3770.+36.*swell.x)/149.);
          core = mix(core,exp(-dot(tongue,tongue)),.79*fold);
          h += (61.*core-21.)*fold;
          mass *= 1.+fold*(1.39*core-.55);
        }
      }
      // Leave the upper, detached wisps free of the heavier droplets.
      float body = rear ? bank*smoothstep(57.,112.,-p.z) : fold;
      float columnWater = body*core;

      // A detached billow has two turbulent boundaries. Dry air removes
      // its underside while the warm updraft carries the crest higher.
      // Wind and gravity flatten the deeper bank into overlapping sheets.
      // Higher wisps move a little faster and form lee curls on the crest.
      float lift = rear ? 51.*swell.x + 26.*roll.x
                        : (69.-26.*fold)*swell.x + (42.-12.*fold)*roll.x;
      float upper = h + lift;
      float lower = 53.+43.*fold-h - 34.*swell.x - 21.*roll.x + 50.*wet;
      lower += bank*(136.-24.*roll.x);
      upper += bank*(4.+13.*roll.y+15.*swell.y);
      if (rear) upper += body*(14.*core-9.);
      // A rising parcel dilutes as it mixes with air above the
      // inversion. Let the billows shade each other along the
      // direction to the warm western side of the sky.
      float saturated = bank*smoothstep(-7.,61.,upper+43.*wet);
      if (min(upper,lower) < -35.) return vec4(0.);
      if (rear) {
        // Dry parcels cross the back of the pass. Erode the crest after
        // saturation is known, leaving the bottom and the near spur alone.
        vec3 column = parcel;
        column.xy = mat2(.8,-.6,.6,.8)*column.xy;
        vec2 draft = field(column/vec3(92.,123.,110.));
        float dry = 1.-smoothstep(-.32,.005,draft.x+.22*draft.y);
        upper -= 25.*dry;
        mass *= 1.-.42*dry;

        // Eddies at two heights in the inversion meet the rising bank.
        // Convergence exposes the lip of one layer above the next.
        vec3 stream = vec3(p.x-.32*p.y-3.05*time,p.y-.66*time,p.z+.113*p.x-.21*time);
        vec2 tail = field(stream/vec3(98.,50.,24.) + vec3(.2*roll.y,.38*swell.y,.11*roll.x));
        // Distant shadow probes resolve the broad column instead of the fine veil.
        vec2 veil = coarse ? vec2(0.) : field(stream/vec3(48.,25.,13.) + vec3(.37*tail.y,.39*tail.x,.27*roll.x));
        float trough = smoothstep(-88.,-19.,lift-h);
        upper += (36.*tail.x+26.*veil.y)*trough;
        wet += trough*(.68*tail.y+.61*veil.x);
        lower += 27.*tail.y;

        // Wind strips streamers off the upwind face of the rising bank.
        // Follow each inclined fold across several steps in depth. Keep
        // the detached high wisps and the cold pool below it undisturbed.
        float face = bank*smoothstep(-149.,-33.,p.x)*(1.-smoothstep(213.,302.,p.x))
                   * smoothstep(40.,96.,-p.z)*(1.-smoothstep(103.,162.,h))
                   * smoothstep(-35.,-13.,upper);
        if (face > 0.) {
          // Rotate the eddies in the direction of travel so that their
          // interpolation planes cannot line up with a shelf of cloud.
          // A 24 m step covers about a third of one cell in depth here.
          vec3 shear = vec3(parcel.x-.16*parcel.y,parcel.y+.19*parcel.x,
                            parcel.z+.045*parcel.x-.031*parcel.y);
          vec3 cells = shear/vec3(27.,87.,15.);
          cells.xz = mat2(.8,-.6,.6,.8)*cells.xz;
          cells.yz = mat2(.882,.471,-.471,.882)*cells.yz;
          vec2 eddy = field(cells+vec3(.26*tail.y,.27*tail.x,.30*roll.y));
          // The return flow wraps shorter curls around the broad eddies.
          // Keep their long axis down the valley so camera and shadow
          // rays can resolve the same gaps through several depth samples.
          vec3 wake = vec3(parcel.x+.12*parcel.y,parcel.y-.23*parcel.x,
                           parcel.z-.071*parcel.x+.018*parcel.y)/vec3(16.,93.,14.);
          wake.xz = mat2(.6,.8,-.8,.6)*wake.xz;
          wake.xy = mat2(.817,-.577,.577,.817)*wake.xy;
          vec2 turn = field(wake+vec3(.43*eddy.y-.16*roll.y,.37*eddy.x,
                                      .28*roll.x-.32*eddy.x));
          float damp = .71*eddy.x+.59*turn.y+.29*eddy.y;
          float pocket = face*(1.-smoothstep(-.35,.30,damp));
          // Evaporating droplets thin the full column beneath a curl.
          // Displace the lip only a few metres so the bank keeps its profile.
          mass *= 1.+.29*face-.75*pocket;
          wet += face*(.52*eddy.x+.55*turn.y)-.21*pocket;
          saturated *= 1.-.72*pocket;
          columnWater *= 1.-.68*pocket;
          upper += face*(12.*eddy.y+7.*turn.x);
        }
      }
      if (!coarse) {
        // The small curls turn in a shorter distance than the long rolls.
        v.x *= rear ? 1.51 : 1.25;
        v.xz += (1.-.53*spill)*vec2(.31,-.22)*roll.yx;
        v.xy = mat2(.817,-.577,.577,.817)*v.xy;
        vec2 curl = field(4.75*v+vec3(0.,5.,.41*swell.x));
        // Small whorls shear independently of the broad updraft. Move
        // them in metres to avoid magnifying the stretched cloud envelope.
        vec3 micro = parcel/vec3(5.7,8.6,4.8);
        micro.yz = mat2(.8,-.6,.6,.8)*micro.yz;
        micro.xz = mat2(.6,.8,-.8,.6)*micro.xz;
        vec2 wisp = field(micro+vec3(.58*curl.y,.45*roll.x,.62*curl.x));
        vec2 fray = field(2.11*micro.yzx+vec3(wisp.y,curl.x,wisp.x));
        upper += (1.-.61*max(saturated,columnWater))*(24.*curl.x + 13.*wisp.x + 7.*fray.x);
        upper += bank*curl.y*(14.-8.*swell.x);
        lower += 23.*curl.y + 15.*wisp.y + 9.*fray.y;
        wet += .59*curl.y + .41*wisp.y + .26*fray.y;
        if (spill > 0.) {
          vec2 wake = field(.36*micro.yzx+vec3(roll.y,swell.x,.38*curl.y));
          wet += spill*(.61*wake.x-.12);
          upper += spill*23.*wake.y;
          lower += spill*14.*wake.x;
        }
      }
      // A moist updraft condenses just under the crest. Its dry flank
      // thins out over a longer distance. Shadow rays see the same core
      // through a wider transition to account for their greater spacing.
      float skin = min(upper,lower);
      float width = coarse ? 15. : (rear ? 5.1 : 5.6)*(1.+body*(.78-.99*core));
      float edge = smoothstep(-width,width,skin);
      float moisture = rear ? .08+1.38*smoothstep(-.27,.30,wet)
                            : .025+1.57*smoothstep(-.18,.22,wet);
      moisture = mix(moisture,.81+.64*smoothstep(-.23,.45,wet),saturated);
      float attenuation = 1.-smoothstep(160.,218.,h);
      float sigma = (rear ? .0046+.013*saturated : .0055)*moisture;
      sigma *= 1.-.53*body*(1.-core);
      float condensed = smoothstep(-1.,25.,skin+9.*wet);
      sigma += columnWater*condensed*(rear ? .011-.008*saturated : .0063);
      return vec4(sigma*mass*edge*attenuation,upper,lower,columnWater);
    }`;
