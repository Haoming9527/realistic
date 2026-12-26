// The terrain and mist have separate WebGL contexts. Share one image per
// resolution, including the result of a missing high-resolution request.
const mountainDepth = (() => {
  const images = new Map();
  return large => {
    if (!images.has(large)) {
      const depth = new Image();
      depth.src = large ? "media/mountains-depth-4k.png?v=1" : "media/mountains-depth.png?v=2";
      images.set(large, depth);
    }
    return images.get(large);
  };
})();

// A shallow moving layer of water droplets in front of the Cycles inversion.
// The terrain and the air share range.py's level camera and an optical axis along Y.
(() => {
  const view = document.querySelector(".vista");
  const canvas = view.querySelector(".vista-air");
  const plate = view.querySelector("img");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let draw, gl, frame = 0, last = null, elapsed = 0;
  let visible = false, loading = false, failed = false;
  let detailed = false, maxUnits = 24;
  // Consume the latest terrain pose when the camera comes to rest.
  let eyeX = 0, eyeY = 0, zoom = 1, pan = 0, lift = 0;
  document.querySelector("#model-canvas")?.addEventListener("mountain-view", ({detail}) => {
    if (eyeX === detail.eye[0] && eyeY === detail.eye[1] && zoom === detail.zoom &&
        pan === (detail.pan ?? 0) && lift === (detail.lift ?? 0)) return;
    [eyeX, eyeY] = detail.eye;
    zoom = detail.zoom;
    pan = detail.pan ?? 0;
    lift = detail.lift ?? 0;
    settle();
  });

  const vertex = `#version 300 es
    out vec2 uv;
    void main() {
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      uv = vec2(p.x, 1.0 - p.y);
      gl_Position = vec4(2.0 * p - 1.0, 0.0, 1.0);
    }`;
  const fragment = `#version 300 es
    precision highp float;
    precision highp int;
    precision highp sampler2D;
    precision highp sampler3D;
    uniform sampler2D terrain;
    uniform sampler2D shade;
    uniform sampler2D valley;
    uniform sampler3D eddies;
    uniform float time;
    uniform vec3 camera; // world X and height, zoom
    uniform vec2 aim; // plate pixels to the right and down
    in vec2 uv;
    out vec4 colour;
    float pixelAngle = 1./7160.;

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
    }

    // The confined air rises in two stages between the spur and the
    // high bank. The lower shoulder conceals the foot of the far one.
    float throat(vec3 p) {
      return smoothstep(-149.,-60.,p.x)*(1.-smoothstep(161.,242.,p.x))
           * smoothstep(-247.,-197.,p.z)*(1.-smoothstep(-85.,-49.,p.z));
    }

    // Resolve the last metre of mixing only at a turbulent boundary.
    // Both the pixel footprint and travel across a filament between
    // successive depth samples limit the spatial frequency we can see.
    float resolvingPower(vec3 p, float distanceToEdge) {
      vec2 slip = p.xz/p.y-vec2(.017,-.027);
      float footprint = max(p.y*pixelAngle,18.*length(slip));
      return (1.-smoothstep(.42,1.08,footprint))
            *(1.-smoothstep(4.,13.,abs(distanceToEdge)));
    }

    // Distort the fine strands with the actual motion of the parent
    // curl. A strand can detach from the crest as its base evaporates.
    vec2 filament(vec3 q, vec2 eddy, vec2 tip) {
      vec3 v = q/vec3(1.62,96.,1.04);
      v.xz = mat2(.882,.471,-.471,.882)*v.xz;
      v.yz = mat2(.64,-.768,.768,.64)*v.yz;
      return field(v+vec3(.86*tip.y-.22*eddy.x,.63*eddy.y,.71*tip.x+.38*eddy.x));
    }

    float boundary(float upper, float width, float detail, float moisture) {
      float radius = mix(width,1.68,detail);
      float body = smoothstep(-radius,radius,upper);
      // In drier air only a fraction of the droplets survive above
      // the sharper interface. Keep their optical depth continuous.
      float spray = smoothstep(-5.5,-.4,upper)*smoothstep(-.24,.28,moisture);
      return body+detail*(.22*spray*(1.-body)-.30*body*(1.-smoothstep(-1.,6.,upper)));
    }

    vec4 layers(vec3 p, bool coarse) {
      vec4 cloud = banks(p,coarse);
      if (p.y <= 4050. || p.y >= 4400.) return cloud;
      float flow = throat(p)*smoothstep(4050.,4109.,p.y)*(1.-smoothstep(4260.,4400.,p.y));
      if (flow <= 0.) return cloud;

      vec3 q = p-vec3(0.,4110.,0.)-time*vec3(3.45,.62,1.09);
      vec3 stream = vec3(q.x+.12*q.y,q.y-.17*q.x,q.z-.28*q.x+.039*q.y);
      vec2 lift = field(stream/vec3(91.,119.,52.)+vec3(7.6,-2.6,.8));
      // Only the updraft follows the tilt of the saddle. The smaller
      // eddies roll back across it as they meet the air above the pass.
      stream.z += .23*q.x;
      // Wrap smaller curls around the updraft. Rotate each set of
      // cells independently and keep the long axes along the pass.
      vec3 v = stream/vec3(37.,99.,16.);
      v.xy = mat2(.8,-.6,.6,.8)*v.xy;
      v.yz = mat2(.817,.577,-.577,.817)*v.yz;
      vec2 curl = field(v+vec3(.61*lift.y,.4*lift.x,-.83*lift.x));
      v = stream/vec3(19.,89.,9.5);
      v.xz = mat2(.6,.8,-.8,.6)*v.xz;
      v.yz = mat2(.8,-.6,.6,.8)*v.yz;
      vec2 twist = field(v+vec3(.47*curl.y,.41*curl.x,.4*lift.y-.53*curl.x));
      // The broad updraft stays tied to the pass while the wind moves
      // individual parcels across it. Wind shear carries the high lip
      // farther over the hollow than its base.
      vec2 rise = p.xy+vec2(33.*lift.y+13.*curl.x-.21*(p.z+146.),39.*lift.x);
      vec2 shoulder = rise-vec2(-21.,4140.);
      shoulder.x -= .31*shoulder.y;
      shoulder /= vec2(79.,111.);
      vec2 head = rise-vec2(94.,4271.);
      head.x += .23*head.y;
      head /= vec2(74.,153.);
      float a = 76.*exp(-dot(shoulder,shoulder));
      float b = 111.*exp(-dot(head,head));
      float column = .5*(a+b+sqrt((a-b)*(a-b)+144.));
      float crest = -193.+.042*(p.y-4190.)+column;
      float upper = crest-p.z+33.*lift.x+14.*lift.y+23.*curl.y+10.*twist.x;
      if (upper < -25. || upper > 159.) return cloud;
      float wet = .64*lift.y+.74*curl.x+.68*twist.y;
      float detail = 0.;
      float spray = 0.;
      if (!coarse) {
        v = vec3(q.x-.08*q.y,q.y+.25*q.x,q.z+.11*q.x+.028*q.y)/vec3(9.,88.,6.);
        v.xy = mat2(.64,.77,-.77,.64)*v.xy;
        v.xz = mat2(.8,-.6,.6,.8)*v.xz;
        vec2 fray = field(v+vec3(.47*twist.x,.42*twist.y,.50*twist.y-.31*curl.x));
        upper += 6.*fray.x;
        wet += .57*fray.y;
        // The direction of shear turns with each eddy. Rotate the small
        // cells in three dimensions so their faces cannot line up along
        // a common streak downwind.
        if (upper < 33.) {
          float skin = 1.-smoothstep(6.,33.,upper);
          vec3 shear = vec3(q.x-.017*q.y,q.y+.11*q.x,q.z+.027*q.y);
          vec3 strand = shear/vec3(6.2,108.,3.6);
          strand.xy = mat2(.54,-.842,.842,.54)*strand.xy;
          strand.yz = mat2(.8,.6,-.6,.8)*strand.yz;
          vec2 fibre = field(strand+vec3(.62*twist.x,.59*fray.y,.73*fray.x+.49*twist.y));
          strand = shear/vec3(2.8,91.,1.9);
          strand.xz = mat2(.735,.678,-.678,.735)*strand.xz;
          strand.xy = mat2(.8,-.6,.6,.8)*strand.xy;
          vec2 tip = field(strand+vec3(.86*fibre.y,.5*fray.x,.74*fibre.x-.32*twist.y));
          upper += skin*(8.*fray.x+11.*fibre.x+6.*tip.y);
          wet += skin*(.84*fibre.y+.56*tip.x);
          detail = resolvingPower(p,upper);
          if (detail > 0.) {
            vec2 tuft = filament(shear,fibre,tip);
            upper += detail*(3.15*tuft.x+.84*tip.x);
            wet += detail*(.29*tuft.y-.045);
            spray = tuft.y+.66*tip.y+.41*fibre.x;
          }
        }
      }
      // Each lobe grows from the same saturated layer. The disordered
      // tips evaporate readily, but the column stays connected below.
      float lower = 62.+.62*column+22.*curl.y-upper+14.*twist.x;
      float core = smoothstep(9.,84.,column);
      float water = mix(smoothstep(-.18,.35,wet),.81+.16*wet,
                        core*smoothstep(-4.,32.,upper));
      float edge = coarse ? smoothstep(-9.,7.,upper) : boundary(upper+.35,4.15,detail,spray);
      float density = flow*edge*smoothstep(-16.,13.,lower)
                    * (.00016+.0032*core+.021*water);
      // Optical depths add. Weight the lighting distances by the share
      // of the light scattered in each of the two intersecting volumes.
      cloud.x += density;
      cloud.yzw = mix(cloud.yzw,vec3(upper,lower,water),density/max(cloud.x,1e-8));
      return cloud;
    }

    // Signed distance into a billow and the change in that distance
    // toward the open sky. Six cells span one period of the volume.
    vec2 billow(vec3 q) {
      return textureLod(eddies,(8.*q+.5)/48.,0.).ba-.5;
    }

    vec4 drift(vec3 p, bool coarse, out float facing) {
      vec4 cloud = layers(p,coarse);
      facing = 0.;
      if (cloud.x <= 0.) return cloud;
      // The inversion breaks up where the two winds meet. Leave the
      // wisps against the cliffs and the still pool beneath it intact.
      float mixing = smoothstep(-142.,-43.,p.x)*(1.-smoothstep(177.,264.,p.x))
                   * smoothstep(56.,97.,-p.z)*(1.-smoothstep(209.,268.,-p.z))
                   * smoothstep(3440.,3620.,p.y)*(1.-smoothstep(4480.,4690.,p.y))
                   * smoothstep(.00008,.0016,cloud.x);
      if (mixing <= 0.) return cloud;

      // The wind stretches the lobes down the valley. Keep several
      // samples along even the smallest curl in the viewing direction.
      vec3 q = p-vec3(0.,4110.,-135.)-time*vec3(3.19,.51,.39);
      q.xz += vec2(-.016,.037)*q.y;
      vec2 bend = field(q/vec3(21.,127.,17.));
      vec3 large = vec3(q.x+.12*q.z,q.y+.21*q.x,q.z-.09*q.x);
      vec2 lobe = billow(large/vec3(51.,158.,32.) + vec3(.39*bend.y,.31*bend.x,-.42*bend.x));
      if (!coarse) {
        vec3 turn = vec3(q.x-.16*q.z,q.y-.19*q.x,q.z+.14*q.x);
        vec2 curl = field(turn/vec3(8.,97.,6.7)+vec3(bend.y,.41*bend.x,-bend.x));
        vec2 lip = billow(turn/vec3(18.,112.,12.) + vec3(.76*bend.x,.47*curl.x,.69*bend.y));
        vec2 tuft = billow(q/vec3(6.3,89.,5.1) + vec3(.85*curl.y,bend.x,-.82*curl.x));
        vec2 fray = billow(large/vec3(2.9,77.,2.5) + vec3(curl.x,lip.x,.94*curl.y));
        float rim = 1.-smoothstep(7.,54.,cloud.y);
        lobe += .65*lip+(.47+.53*rim)*(.43*tuft+.25*fray);
        facing = mixing*(.29+.54*rim)*lobe.y;
      }

      // Dry air eats into the droplet column between adjacent lobes.
      // Let the broader lobes cast a shadow on the bank behind them.
      float water = smoothstep(-.19,.17,lobe.x);
      cloud.x *= 1.+mixing*(1.15*water-.56);
      cloud.w *= 1.-.49*mixing*(1.-water);

      // Dry air crosses the nearer rolls in long channels. An opening
      // spans several depth samples, exposing the solid bank farther
      // up the pass. Shadow rays follow the same depleted columns.
      float channel = mixing*(1.-smoothstep(4280.,4430.,p.y));
      if (channel > 0.) {
        vec3 current = vec3(q.x-.22*q.z,q.y,q.z+.24*q.x);
        vec2 draft = field(current/vec3(34.,311.,22.)+vec3(11.3,2.8,1.9));
        float humidity = .83*draft.x+.24*draft.y+.44*bend.y+.29*lobe.x;
        float dry = 1.-smoothstep(-.32,-.04,humidity);
        float wet = smoothstep(.02,.24,humidity);
        float loss = (.94-.38*smoothstep(18.,93.,cloud.y))*dry;
        cloud.x *= 1.+channel*(.14*wet-loss);
        cloud.w *= 1.-.78*channel*dry;
      }
      return cloud;
    }

    // Dilute strands can occupy the same volume as a denser curl.
    // Weight their exposure and local thickness by extinction.
    void entrain(inout vec4 cloud, inout float facing, inout float fringe,
                 float sigma, vec3 parcel) {
      if (sigma <= 0.) return;
      cloud.x += sigma;
      float share = sigma/cloud.x;
      cloud.yzw = mix(cloud.yzw,parcel,share);
      fringe = mix(fringe,1.,share);
      facing *= 1.-share;
    }

    // Dry wind folds the lip of the inversion back into itself. Follow
    // its changing depth down the pass, then advect smaller eddies inside
    // that moving cross section. The shaded foot trails the crest.
    vec4 mist(vec3 p, bool coarse, out float facing, out float front, out float fringe) {
      vec4 cloud = drift(p,coarse,facing);
      front = 0.;
      fringe = 0.;
      if (p.y <= 3780. || p.y >= 4340. || p.z >= -46. || p.z <= -223.
          || p.x <= -149. || p.x >= 283.) return cloud;
      float flow = smoothstep(3780.,3880.,p.y)*(1.-smoothstep(4240.,4340.,p.y))
                 * smoothstep(-105.,-54.,p.x)*(1.-smoothstep(149.,212.,p.x))
                 * smoothstep(-223.,-190.,p.z);
      flow *= 1.-mix(smoothstep(-111.,-95.,p.z),smoothstep(-70.,-46.,p.z),
                     smoothstep(4050.,4124.,p.y));
      float spill = smoothstep(-149.,-72.,p.x)*(1.-smoothstep(204.,283.,p.x))
                  * smoothstep(4050.,4130.,p.y)*(1.-smoothstep(4230.,4340.,p.y))
                  * smoothstep(-181.,-152.,p.z)*(1.-smoothstep(-72.,-46.,p.z));
      if (flow <= 0. && spill <= 0.) return cloud;

      vec3 q = p-vec3(73.,4140.,-99.)-time*vec3(3.74,.64,.48);
      q.xz += vec2(-.017,.027)*q.y;
      vec3 u = q/vec3(43.,156.,24.);
      u.xy = mat2(.87,-.49,.49,.87)*u.xy;
      vec2 lift = field(u+vec3(1.3,2.9,.4));
      u = vec3(q.x+.31*q.z,q.y-.32*q.x,q.z-.17*q.x)/vec3(22.,114.,14.);
      u.xz = mat2(.63,.78,-.78,.63)*u.xz;
      vec2 curl = field(u+vec3(.68*lift.y,.52*lift.x,-.61*lift.x));

      // Wind brings thin vapour up the near shoulder, then carries it
      // beyond the crest. The updraft bends both the dense front and
      // this dilute wake, but the exposed strands travel faster.
      float side = p.x+24.*lift.y;
      spill *= 1.-smoothstep(0.,76.,side)+smoothstep(98.,177.,side);
      if (spill > 0.) {
        float carry = smoothstep(-96.,93.,p.x+27.*lift.y);
        float ridge = -132.+54.*carry-34.*smoothstep(111.,251.,p.x);
        float offset = p.y-4148.-49.*carry-56.*lift.x;
        float crest = ridge+18.*lift.y+12.*curl.y-.12*offset*lift.x-p.z;
        if (crest > -19. && crest < 42.) {
          vec3 wind = q+time*vec3(-.93,0.,.26);
          vec3 strip = vec3(wind.x+.25*wind.z,wind.y+.19*wind.x,wind.z-.06*wind.x)
                     / vec3(61.,128.,11.);
          strip.xy = mat2(.8,-.6,.6,.8)*strip.xy;
          vec2 wake = field(strip+vec3(3.7+.4*lift.y,.8+.38*curl.x,2.8+.7*lift.x+.26*curl.y));
          float above = crest+15.*wake.x;
          float wet = .88*wake.y+.62*curl.x+.53*lift.y;
          if (!coarse && above > -11.4 && above < 34.) {
            vec3 v = wind/vec3(17.,94.,4.4);
            v.xz = mat2(.8,.6,-.6,.8)*v.xz;
            v.yz = mat2(.63,-.78,.78,.63)*v.yz;
            vec2 fray = field(v+vec3(.6*curl.y,.73*wake.x,.82*wake.y-.45*curl.x));
            above += 6.6*fray.x;
            wet += .48*fray.y;
          }
          // Evaporation from below lets the distant wall show through
          // between curls. Keep the strands in the light probes as well.
          float below = 12.+9.*curl.x+10.*curl.y-above;
          float water = smoothstep(-.25,.18,wet);
          float sigma = .0056*spill*water*smoothstep(-8.,5.,above)*smoothstep(-9.,6.,below);
          entrain(cloud,facing,fringe,sigma,vec3(above,below,.18+.42*water));
        }
      }

      // The updraft turns over the saddle and spills down the near face.
      // Trace the bend across the pass and sample the approaching spur.
      // The higher the rock ahead, the more the current turns upward.
      if (p.y > 4050. && p.y < 4190. && side > -19. && side < 177. && p.z > -162.) {
        float along = p.x-68.+16.*lift.y;
        float bend = sqrt(along*along+625.)-25.;
        float depth = p.y-4091.-22.*lift.x-18.*curl.y+.14*along;
        float offset = -78.-.13*along-.57*bend+17.*lift.x+15.*curl.y+.13*depth-p.z;
        if (abs(offset) < 49. && abs(depth) < 84.) {
          vec2 spur = vec2(p.x+56.,4104.+.28*(p.y-4091.));
          float deflection = smoothstep(.025,.266,textureLod(valley,cell(spur),0.).r)-.52;
          offset += 9.*deflection;
          float dry = -76.+16.*curl.y+8.*lift.x;
          float extent = smoothstep(-19.,47.,side)*(1.-smoothstep(121.,177.,side))
                       * smoothstep(4050.,4079.,p.y)*(1.-smoothstep(4110.,4190.,p.y))
                       * smoothstep(-162.,-136.,p.z)*(1.-smoothstep(dry,-46.,p.z))
                       * (1.-smoothstep(29.,84.,abs(depth)));
          vec3 wind = q-vec3(13.,0.,0.)+time*vec3(-1.04,0.,.12);
          wind.x += 6.*curl.y+10.*lift.x+4.*deflection;
          wind.z += .08*wind.x+.51*bend-7.+13.*curl.x-12.*lift.x-7.*deflection;
          vec3 v = vec3(wind.x,wind.y+.2*wind.x,wind.z)/vec3(25.,108.,11.);
          v.xy = mat2(.8,-.6,.6,.8)*v.xy;
          vec2 fall = field(v+vec3(3.2+.45*curl.y,2.2+.45*lift.y,.67+.64*curl.x+.53*lift.x));
          float wet = .91*fall.x+.38*lift.y+.39*curl.y+.24*curl.x-.045;
          wet -= .106*smoothstep(-94.,-57.,p.z+9.*curl.x);
          float above = 14.+offset+15.*fall.y;
          float below = 18.-offset+19.*curl.x-12.*fall.y;
          if (!coarse) {
            // Smaller fragments turn back inside the curl. Dry gaps
            // open along its length as well as between adjacent folds.
            wind.x -= 7.*fall.y+5.*curl.x;
            wind.z += 4.*fall.x-3.*curl.y-14.*curl.x;
            v = vec3(wind.x+.17*wind.z,wind.y,wind.z-.05*wind.x)/vec3(7.4,94.,4.2);
            v.xz = mat2(.71,.704,-.704,.71)*v.xz;
            v.yz = mat2(.62,-.78,.78,.62)*v.yz;
            vec2 thread = field(v+vec3(.73*fall.y,.37*curl.x,.79*fall.x-.4*lift.y));
            wet += .96*thread.y;
            above += 6.*thread.x;
            below += 4.*thread.y;
          }
          float water = smoothstep(-.21,.18,wet);
          float sigma = .0108*extent*water*smoothstep(-7.,8.,above)*smoothstep(-8.,7.,below);
          entrain(cloud,facing,fringe,sigma,vec3(above,below,.16+.52*water));
        }
      }
      if (flow <= 0.) return cloud;

      // Convergence at the updraft rolls the bank towards the open gap.
      // Deflect its leading face independently at each height. A ray
      // passing through the lip can leave and re-enter the same roll.
      float rise = smoothstep(-41.,83.,p.x+18.*lift.y);
      float axis = 3948.+186.*rise+74.*lift.x+32.*curl.y;
      float base = -150.+54.*rise-34.*smoothstep(112.,195.,p.x)
                  +24.*lift.y+11.*curl.x;
      float h = p.z-base;
      float depth = (p.y-axis-26.*tanh(h/16.))/92.;
      float upper = 18.+23.*curl.x+11.*curl.y-14.*depth*depth-h
                  +13.*depth*exp(-depth*depth);
      float lower = 17.+15.*lift.y-9.*curl.y-11.*depth*depth+h;
      if (min(upper,lower) < -19.) return cloud;

      // Entrained dry air opens real windows between denser parcels.
      // The same channels attenuate the western and overhead light.
      u = vec3(q.x-.27*q.z,q.y,q.z+.22*q.x)/vec3(32.,143.,21.);
      vec2 roll = billow(u+vec3(.45*curl.y,.53*curl.x,-.75*lift.x));
      float wet = .77*curl.y+.61*lift.x+.98*roll.x;
      float detail = 0.;
      float spray = 0.;
      if (!coarse) {
        vec3 w = q/vec3(8.2,107.,5.8);
        w.xy = mat2(.8,.6,-.6,.8)*w.xy;
        w.yz = mat2(.72,-.694,.694,.72)*w.yz;
        vec2 edge = field(w+vec3(.83*curl.y,-.61*roll.x,.7*curl.x-.39*lift.y));
        w = q/vec3(3.3,89.,2.2);
        w.xz = mat2(.54,-.842,.842,.54)*w.xz;
        w.xy = mat2(.63,.78,-.78,.63)*w.xy;
        vec2 tip = field(w+vec3(edge.y,.73*curl.y,-.82*edge.x+.26*roll.x));
        upper += 13.*edge.x+7.*tip.y;
        lower += 9.*edge.y-6.*tip.x;
        wet += .59*edge.y+.38*tip.x;
        detail = resolvingPower(p,min(upper,lower));
        if (detail > 0.) {
          vec2 tuft = filament(q,edge,tip);
          upper += detail*(3.16*tuft.y+.94*tip.x);
          lower -= detail*2.3*tuft.x;
          wet += detail*(.32*tuft.x-.056);
          spray = tuft.x+.67*tip.y-.47*edge.y;
        }
      }
      float water = smoothstep(-.125,.22,wet);
      float skin = coarse ? smoothstep(-5.8,5.8,upper) : boundary(upper,2.8,detail,spray);
      float sigma = flow*skin*smoothstep(-7.,6.,lower)
                  * (.00032+.032*water);
      if (sigma <= 0.) return cloud;
      cloud.x += sigma;
      front = sigma/cloud.x;
      fringe *= 1.-front;
      cloud.yzw = mix(cloud.yzw,vec3(upper,lower,water),front);
      facing = mix(facing,.69*roll.y,front);
      return cloud;
    }

    // The plan-view map records the highest point of rock in each cell.
    float clearance(vec3 p, float height) {
      return smoothstep(0.,13.,p.z-(height*690.-400.));
    }

    float extinction(vec3 p) {
      float ground = textureLod(valley,cell(p.xy),0.).r;
      float facing, front, fringe;
      return mist(p,true,facing,front,fringe).x*clearance(p,ground);
    }

    // Intersect the moved ray with the original camera's depth map. Probe
    // the buttress and ridges near to far so a newly overlapping cliff can
    // hide the mist. Refine each candidate using its actual measured depth.
    vec2 rockUV(vec2 base) {
      if (all(equal(camera.xy,vec2(0.)))) return base;
      vec2 shift = 7160.*vec2(camera.x,-camera.y)/vec2(1920.,1460.);
      const float layers[5] = float[5](1825.,3100.,3650.,4200.,4800.);
      vec2 fallback = base;
      float farthest = 0.;
      for (int i=0; i<5; ++i) {
        vec2 sampleUV = base+shift*(1./layers[i]-1./5300.);
        float d = textureLod(terrain,sampleUV,0.).r*12750.;
        if (d > farthest) {
          farthest = d;
          fallback = sampleUV;
        }
        if (abs(d-layers[i]) > 350.) continue;
        vec2 hit = base+shift*(1./d-1./5300.);
        if (abs(textureLod(terrain,hit,0.).r*12750.-d) <= 150.) return hit;
      }
      // A strip revealed behind a cliff has no original first hit.
      return fallback;
    }

    // A downsampled pixel may cover several camera texels. On a single slope
    // keep the center hit. At a cliff retain both rock depths and weight
    // the two ray endings by the visible area of each surface.
    vec2 surfaces(vec2 uv, vec2 size, vec2 halfSize, out vec2 through) {
      vec2 offset = .95*halfSize/size;
      float center = textureLod(terrain,uv,0.).r*12750.;
      through = vec2(0.,1.);
      // At native resolution each ray ends on its own depth sample.
      if (halfSize.x <= .501) return vec2(center);
      vec4 corners = 12750.*vec4(
        textureLod(terrain,uv-offset,0.).r,
        textureLod(terrain,uv+offset,0.).r,
        textureLod(terrain,uv-vec2(offset.x,-offset.y),0.).r,
        textureLod(terrain,uv+vec2(offset.x,-offset.y),0.).r);
      vec2 low = min(corners.xy,corners.zw), high = max(corners.xy,corners.zw);
      float front = min(center,min(low.x,low.y));
      float back = max(center,max(high.x,high.y));
      // The depth map is quantized in 50 metre bins.
      if (back-front < 125.) return vec2(center);

      vec2 pixel = uv*size;
      vec2 lo = max(vec2(0.),pixel-halfSize);
      vec2 hi = min(size,pixel+halfSize);
      float area = 0.;
      for (int y=int(lo.y);y<int(ceil(hi.y));++y) {
        for (int x=int(lo.x);x<int(ceil(hi.x));++x) {
          vec2 texel = vec2(x,y);
          vec2 overlap = min(texel+1.,hi)-max(texel,lo);
          float depth = texelFetch(terrain,ivec2(x,y),0).r*12750.;
          if (abs(depth-front) < abs(depth-back)) area += overlap.x*overlap.y;
        }
      }
      float cover = clamp(area/((hi.x-lo.x)*(hi.y-lo.y)),0.,1.);
      through = vec2(cover,1.-cover);
      return vec2(front,back);
    }

    // A fixed sensor sample per pixel. Independent channels from the
    // same integer hash supply an approximately normal luminance error.
    float sensor(ivec2 pixel) {
      uint key = uint(pixel.x)+4096u*uint(pixel.y);
      key = (key ^ (key >> 16u)) * 0x7feb352du;
      key = (key ^ (key >> 15u)) * 0x846ca68bu;
      key ^= key >> 16u;
      uvec3 taps = (uvec3(key) >> uvec3(0,10,20)) & uvec3(1023);
      return (float(taps.x+taps.y+taps.z)-1534.5)/512.;
    }

    void main() {
      colour = vec4(0.);
      const vec2 frame = vec2(1920.,1460.);
      vec2 base = uv;
      if (camera.z != 1. || any(notEqual(aim,vec2(0.))))
        base = .5+(uv-.5-aim/frame)/camera.z;
      vec2 pixel = base*frame;
      vec2 size = vec2(textureSize(terrain,0));
      vec2 halfSize = .5*fwidth(uv*size)/camera.z;
      pixelAngle = (3840./7160.)*halfSize.x/size.x;
      if (pixel.y < 875.-abs(camera.y)) return;
      vec2 through;
      vec2 depth = surfaces(clamp(rockUV(base),0.,1.),size,halfSize,through);
      if (depth.y <= 3160.) return;
      // The terrain camera tracks the same point 5300 m down the valley.
      vec2 slope = vec2(pixel.x-960.,956.-pixel.y)/7160.-camera.xy/5300.;
      // Split the depth cells where the wind turns over the pass. Fade
      // the split continuously into the surrounding air, keeping the
      // endpoints of the original intervals fixed on both sides.
      const float strideM = 24.;
      vec2 pass = camera.xy+4140.*slope;
      float refine = smoothstep(-101.,-16.,pass.x)*(1.-smoothstep(126.,210.,pass.x))
                   * smoothstep(-182.,-122.,pass.y)*(1.-smoothstep(-58.,-40.,pass.y));
      // Skip the dry approach without changing the phase of the steps.
      vec2 lo = camera.xy+min(slope*3160.,slope*4040.);
      float first = lo.x < -11. ? 3160. : 3180.+407.*smoothstep(-303.,48.,lo.x);
      float highest = top(vec3(lo.x,4040.,0.),false)+90.;
      if (lo.x >= 242. || lo.y >= highest) first = 4050.;
      if (depth.y <= first) return;
      const vec3 west = normalize(vec3(-.64,.845,.24));
      for (int i=2*int((first-3160.)/strideM);i<154;) {
        float d = 3160.+strideM*float(i>>1);
        float split = (d >= 4048. && d < 4336.) ? 12.*refine : 0.;
        float span = strideM;
        if (split > .01) {
          if ((i & 1) == 0) span = split;
          else {
            d += split;
            span -= split;
          }
          ++i;
        } else i += 2;
        if (d >= depth.y || colour.a > .986) break;
        vec2 lengthM = clamp(depth-d,0.,span);
        vec2 gap = depth-d-.5*lengthM;
        d += .5*lengthM.y;
        vec3 p = vec3(camera.x+slope.x*d,d,camera.y+slope.y*d);
        if (p.z >= 33.) break;
        float facing, front, fringe;
        vec4 cloud = mist(p,false,facing,front,fringe);
        if (cloud.x <= 0.) continue;
        vec2 index = cell(p.xy);
        vec3 relief = textureLod(valley,index,0.).rgb;
        cloud.x *= clearance(p,relief.r);
        if (cloud.x <= 0.) continue;
        // The two paths share density and lighting, but each stops at
        // its own wall. Update transmittance before combining radiance.
        vec2 air = through*(1.-exp(-lengthM*cloud.x*smoothstep(0.,96.,gap)));
        through -= air;

        // The blocker distance sets the penumbra of the 21 degree source.
        float radius = max(2.,.18534*2000.*relief.b);
        float rise = p.z-(relief.g*690.-400.);
        float western = smoothstep(-radius,radius,rise);
        float bowl = max(fringe,throat(p)*smoothstep(3390.,3580.,p.y)*(1.-smoothstep(4450.,4640.,p.y)));
        if (bowl > 0.) {
          // Project the two sides of the western sky onto the ridge at
          // the blocker distance. A narrow saddle may admit only part
          // of the source even when its centre is above the skyline.
          vec2 across = .60*radius*vec2(.797,.604);
          vec2 rim = vec2(textureLod(valley,cell(p.xy-across),0.).g,
                          textureLod(valley,cell(p.xy+across),0.).g);
          vec2 edges = p.z-(690.*rim-400.);
          vec2 visible = smoothstep(-.80*radius,.80*radius,edges);
          float aperture = .46*western+.27*(visible.x+visible.y);
          western = mix(western,aperture,bowl);
        }
        // The diffuse sky remains visible past the edge of the western source.
        float deep = smoothstep(3950.,4110.,p.y);
        float exposure = mix(1.,.69+.34*smoothstep(-1.1,.47,rise/(radius+45.)),deep);
        float shelter = bowl*(1.-western);
        exposure *= 1.+.13*bowl-.53*shelter;
        exposure *= 1.-.22*fringe*shelter;
        float overlap = bowl*smoothstep(3670.,3850.,p.y)*(1.-smoothstep(4390.,4630.,p.y));
        float cap = max(cloud.y,0.);
        // Under a curling lip the bank also screens the side of the
        // diffuse sky. The overhang ends in the clear air below the curl.
        float overhang = max(0.,cap-cloud.z);
        // The water above a droplet scatters some of the skylight away.
        // Local optical depth carries this shadow inside a thick fold.
        float waterDepth = cloud.w*cap*cloud.x;
        float vault = exp(-.025*cap-.019*overhang-.67*waterDepth);
        float sky = .52*vault + .19*exp(-.014*cap-.018*overhang-117.*cloud.x);
        float slopeLight = 0.;
        float pocket = 0.;
        float rimScatter = 1.;
        if (western > 0.) {
          float nearFog = extinction(p+west*mix(27.+14.*deep,29.,overlap));
          float farFog = extinction(p+west*mix(93.+39.*deep,108.,overlap));
          float path = (49.+22.*deep)*nearFog+(91.+57.*deep)*farFog;
          if (overlap > 0.) {
            // Compare the two sides of a metre-scale filament. The
            // adjacent column of water supplies the light scattered
            // back through it. Isolated spray receives much less.
            vec3 lip = p+vec3(-.76,.86,.51);
            float turn, edge, tail;
            float film = mist(lip,false,turn,edge,tail).x;
            film *= clearance(lip,textureLod(valley,cell(lip.xy),0.).r);
            float gradient = (cloud.x-film)/(.006+cloud.x+film);
            float side = overlap*smoothstep(0.,.17,western);
            slopeLight = side*gradient*inversesqrt(.51+gradient*gradient);
            float support = smoothstep(.001,.018,cloud.x+.36*film)
                          * smoothstep(3.,24.,cloud.z+cap);
            rimScatter = mix(1.,.21+.65*support,overlap);
            path = mix(path,9.*film+55.*nearFog+110.*farFog,overlap);
            pocket = side*(1.-exp(-24.*film-24.*nearFog-.40*path));
            exposure *= 1.-.36*pocket;
          }
          float tau = mix(9.+3.*deep,3.,overlap)*cloud.x + path;
          // Adjacent billows also occlude the diffuse western hemisphere.
          // Fade this contribution smoothly as the rock hides the source.
          float gapLight = bowl*smoothstep(.10,.81,western);
          float scattered = mix(.39+.61*exp(-1.24*path),
                                .23+1.10*exp(-1.58*path),gapLight);
          float nearSky = 1.-.43*bowl*western*(1.-exp(-path));
          exposure *= mix(nearSky,mix(1.,scattered,smoothstep(0.,.17,western)),deep);
          western *= exp(-1.58*tau);
          sky += (.52+.23*bowl)*western*exp(-.60*tau-.014*cap);
          // Only a thin edge with a clear path to the western sky can
          // transmit this grazing light across the crest.
          sky += overlap*rimScatter*(.19+.51*front)*western*exp(-.077*cap-46.*nearFog);
        }

        // The small solar disk clears a different part of the terrain.
        float blocker = textureLod(shade,index,0.).r*690.-400.;
        float r = max(1.4,.00465*(5280.-d));
        float sun = smoothstep(-r,r,p.z-blocker);
        float opening = smoothstep(-436.,-27.,p.z-blocker);
        // Denser curls shade the droplets immediately below them.
        if (cap < 51. || (deep > 0. && cap < 127.)) {
          // Look up through the lip near the crest, then out through the
          // front of the bank from inside the hollow. The same overhead
          // curl screens a wider patch of sky as the column thickens.
          float hollow = deep*smoothstep(21.,66.,cap);
          float ceiling = extinction(p+vec3(-7.,5.,14.)+hollow*vec3(-6.,-22.,14.));
          if (cap < 51.) {
            float veil = extinction(p+vec3(-33.,7.,31.));
            float surface = 1.-cloud.w*smoothstep(28.,51.,cap);
            surface *= 1.-mix(bowl,1.,deep)*smoothstep(36.,51.,cap);
            sky *= exp(-surface*((30.+24.*overlap)*ceiling+(47.+17.*overlap)*veil));
            float glancing = exp(-(.049-.021*cloud.w)*cap-54.*ceiling-61.*veil);
            float crest = front*rimScatter*(.19+.31*western)*exp(-.080*cap);
            sky += surface*(.32-.14*deep+.26*cloud.w-.13*shelter+crest)*glancing;
          }
          // Deep in the bank, light leaks in from the valley between
          // successive lobes. Only the diffuse component reaches this far.
          float openingSky = .46*exp(-.011*cap-147.*ceiling-48.*cloud.x);
          sky += hollow*(1.-smoothstep(91.,127.,cap))*(openingSky-.68*sky);
        }
        // Local scattering catches the upper windward rim of each curl.
        // Its underside receives only light scattered by nearby droplets.
        exposure *= 1.-front*.43*(1.-exp(-.032*cap-.058*overhang));
        float rimLight = 1.-.51*shelter;
        sky = exposure*(sky*exp(1.87*rimLight*facing+slopeLight)+.17*rimLight*max(0.,facing));
        // Gradually limit the combined radiance where both faces catch
        // the same light. Retain variation in the brightest filaments.
        sky /= 1.+.13*overlap*sky;

        // A mountain can hide the entire solar disk while leaving the broad
        // western sky visible. Integrate indirect light in linear space. The
        // vault and western gap have separate limits on their radiance, so
        // a highly exposed patch of mist in shade cannot glow like the sun.
        float stand = smoothstep(8.,98.,p.z-(relief.r*690.-400.));
        float ambient = (1.-.24*shelter)*(1.-.19*pocket);
        vec3 multiple = mix(vec3(.079,.087,.117),vec3(.110,.102,.112),opening);
        float dome = sky/(.55+sky);
        float fill = (.81+.19*stand)*(.86+.14*opening);
        vec3 scatteredSky = dome*fill*vec3(.248,.238,.242);
        // Western sky luminance is about 9.5% of direct solar irradiance.
        // Water between adjacent billows has already attenuated this term.
        float glancing = western*stand*(.21+.79*vault)*(.24+.76*dome)*(1.-.51*fringe);
        vec3 rim = glancing*vec3(.149,.097,.065);
        vec3 direct = sun*vault*vec3(1.52,.85,.39);
        vec3 light = ambient*multiple+scatteredSky+rim+direct;
        colour += vec4(light,1.)*(air.x+air.y);
      }
      // Convert accumulated radiance to the page's sRGB space once per
      // pixel. Browser compositing expects premultiplied display values.
      if (colour.a <= 0.) return;
      vec3 linear = clamp(colour.rgb/colour.a,vec3(0.),vec3(1.));
      vec3 display = mix(12.92*linear,1.055*pow(linear,vec3(1./2.4))-.055,
                         greaterThan(linear,vec3(.0031308)));
      colour.rgb = colour.a*display;
      // The still carries sensor grain. Restore only the variance lost
      // as the moving, premultiplied cloud obscures that exposure.
      float a = clamp(colour.a,0.,1.);
      float grain = sensor(ivec2(gl_FragCoord.xy)) * (.82/255.) * sqrt(a*(2.-a));
      colour.rgb = clamp(colour.rgb+grain, vec3(0.), vec3(a));
    }`;

  // Pack the billows beside the two wind fields so they share the same
  // trilinear sampler. Each rising parcel contributes a rounded front.
  function turbulence() {
    const field = new Uint8Array(4 * 48 ** 3);
    let seed = 142;
    function random() {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    }
    for (let i = 0; i < field.length; i += 4) {
      field[i] = 256 * random();
      field[i + 1] = 256 * random();
    }

    // Splat the distance to each parcel only as far as its neighbours.
    // All three faces wrap so a curl can cross the tile in any direction.
    const distance = new Float32Array(48 ** 3).fill(64);
    function index(x, y, z) {
      return (x + 48) % 48 + 48 * ((y + 48) % 48 + 48 * ((z + 48) % 48));
    }
    for (let k = 0; k < 48; k += 8) {
      for (let j = 0; j < 48; j += 8) {
        for (let i = 0; i < 48; i += 8) {
          const cx = i + 8 * random(), cy = j + 8 * random(), cz = k + 8 * random();
          const scale = .84 + .32 * random();
          for (let z = Math.floor(cz) - 8; z <= cz + 9; ++z) {
            const dz = (z - cz) ** 2;
            for (let y = Math.floor(cy) - 8; y <= cy + 9; ++y) {
              const dyz = dz + (y - cy) ** 2;
              for (let x = Math.floor(cx) - 8; x <= cx + 9; ++x) {
                const n = index(x, y, z);
                distance[n] = Math.min(distance[n], scale * (dyz + (x - cx) ** 2));
              }
            }
          }
        }
      }
    }
    for (let i = 0; i < distance.length; ++i) distance[i] = Math.sqrt(distance[i]);

    // Convolve over the open western sky once, before any ray is traced.
    // Subtracting the opposite lobe gives zero response in uniform fog.
    function at(x, y, z) {
      return distance[index(x, y, z)];
    }
    for (let z = 0; z < 48; ++z) {
      for (let y = 0; y < 48; ++y) {
        for (let x = 0; x < 48; ++x) {
          const i = index(x, y, z);
          const light = .073 * (at(x-1,y,z+2) - at(x+1,y,z-2))
                      + .045 * (at(x-2,y+1,z+1) - at(x+2,y-1,z-1))
                      + .038 * (at(x-1,y,z+1) - at(x+1,y,z-1));
          field[4*i+2] = Math.round(255 * (1 - distance[i] / 8));
          field[4*i+3] = Math.round(255 * Math.min(1, Math.max(0, .5 + light)));
        }
      }
    }
    return field;
  }

  async function renderer(image, shadow, relief) {
    const parallel = gl.getExtension("KHR_parallel_shader_compile");
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    // Let the browser handle input while the volume shader links.
    while (parallel && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) {
      await new Promise(requestAnimationFrame);
      // Loss invalidates the program even if the context is restored
      // before the next animation frame.
      if (!gl || gl.isContextLost()) return;
      if (!active()) {
        gl.deleteProgram(program);
        return;
      }
    }
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_3D, gl.createTexture());
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, 48, 48, 48, 0, gl.RGBA, gl.UNSIGNED_BYTE, turbulence());
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.uniform1i(gl.getUniformLocation(program, "eddies"), 1);
    function map(image, name, unit, internal, format, filter = gl.LINEAR) {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, internal, format, gl.UNSIGNED_BYTE, image);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.uniform1i(gl.getUniformLocation(program, name), unit);
    }
    map(image, "terrain", 0, gl.R8, gl.RED, gl.NEAREST);
    map(shadow, "shade", 2, gl.R8, gl.RED);
    map(relief, "valley", 3, gl.RGB8, gl.RGB);
    const time = gl.getUniformLocation(program, "time");
    const camera = gl.getUniformLocation(program, "camera");
    const aim = gl.getUniformLocation(program, "aim");
    if (gl.getError() !== gl.NO_ERROR) throw Error("Cannot initialize air textures");
    return seconds => {
      // On a tall phone most of the wide canvas is outside the viewport.
      // Keep a margin for motion between ticks. Static crops use object-fit,
      // so only scissor a canvas transformed as a whole.
      const {width, height} = canvas;
      let x0 = 0, x1 = width, y0 = 0;
      // At the closest mist sample (3160 m), vertical travel shifts the
      // upper boundary by less than one plate pixel per metre.
      const top = 730 + zoom * (875 - 730 - Math.abs(eyeY)) + lift;
      const y1 = Math.ceil(height * (1460-top) / 1460);
      if (document.documentElement.classList.contains("travel")) {
        const box = canvas.getBoundingClientRect();
        if (box.width > innerWidth) {
          x0 = Math.max(0, Math.floor(-box.left * width / box.width) - 32);
          x1 = Math.min(width, Math.ceil((innerWidth - box.left) * width / box.width) + 32);
        }
        // Once the arch has cleared, the stage crops the foot of the plate.
        // Use its own bottom edge so scrolling the stage away cannot cut the fog.
        if (width > 1920 && view.style.clipPath === "none") {
          const crop = box.bottom - view.getBoundingClientRect().bottom;
          y0 = Math.max(0, Math.floor(crop * height / box.height) - 32);
        }
      }
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.SCISSOR_TEST);
      gl.scissor(x0, y0, Math.max(0,x1-x0), Math.max(0,y1-y0));
      gl.uniform1f(time, seconds);
      gl.uniform3f(camera, eyeX, eyeY, zoom);
      gl.uniform2f(aim, pan, lift);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.disable(gl.SCISSOR_TEST);
    };
  }

  const compact = matchMedia("(max-width: 760px), (pointer: coarse)");

  // Keep at most one draw in flight. Even when the wind clock pauses,
  // the GPU must still finish its outstanding frame.
  let pending = null, misses = 0, timedFrame = false;
  let fastFrames = 0, nativeTrial = false;
  let software = false, readyAt = 0, submitted = 0;

  function tick(now) {
    // sync() cancels this request on pause or failure.
    frame = requestAnimationFrame(tick);
    const interval = compact.matches ? 1000 / 15 : 1000 / 20;
    if (last !== null && now - last < interval - 1) return;
    if (now < readyAt) return;
    if (!active()) return sync();

    // Advance through busy frames, even if the browser skipped several ticks.
    // On resume the null clock excludes the entire hidden interval.
    // A pre-resize or pre-pause draw still owns its fence, but its timing
    // says nothing about the new workload.
    if (last === null) timedFrame = false;
    else elapsed += (now - last) / 1000;
    last = now;
    if (pending) {
      const status = gl.clientWaitSync(pending, 0, 0);
      if (status === gl.TIMEOUT_EXPIRED) {
        ++misses;
        return;
      }
      gl.deleteSync(pending);
      pending = null;
      if (status === gl.WAIT_FAILED) {
        failed = true;
        return sync();
      }
      // Avoid submitting an expensive full-size draw to a slow GPU.
      // Test on the real valley crop, then try native resolution once.
      const previousWidth = canvas.width;
      fastFrames = timedFrame && !misses ? fastFrames + 1 : 0;
      if (fastFrames === 2 && !nativeTrial) {
        nativeTrial = true;
        maxUnits = 40;
        sync();
        last = now;
      } else if (timedFrame && misses >= 2 && canvas.width > 2304) {
        // Draw again immediately after resizing to avoid a blank frame.
        maxUnits = 24;
        sync();
        last = now;
      }
      misses = 0;
      // Software compositing can stall animation callbacks for the entire
      // draw. Give input and scrolling a turn before submitting another.
      if (software && previousWidth === canvas.width && now - submitted > 180) {
        readyAt = now + 220;
        return;
      }
    }

    timedFrame = detailed && canvas.width > 1920;
    submitted = now;
    // Reveal only the new pose. The previous frame may still have been
    // in flight when the user started moving.
    if (canvas.hidden) {
      canvas.hidden = false;
      canvas.animate({opacity: [0, 1]}, 180);
    }
    draw(elapsed);
    pending = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!pending) {
      failed = true;
      return sync();
    }
    gl.flush();
  }

  async function start(large) {
    loading = true;
    try {
      const depth = mountainDepth(large);
      if (draw) {
        // A window moved to a larger display. Update the existing terrain
        // texture on unit zero without recompiling the volume shader.
        await depth.decode();
        if (!draw || !active() || canvas.width <= 1920) return;
        gl.activeTexture(gl.TEXTURE0);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, depth);
        if (gl.getError() !== gl.NO_ERROR) throw Error("Cannot upgrade terrain depth");
        detailed = true;
        return;
      }
      const shadow = new Image(), relief = new Image();
      shadow.src = "media/mountains-sun.png?v=2";
      relief.src = "media/mountains-wind.png?v=1";
      // Both depth sizes require the same light maps. Retrying a smaller
      // depth cannot repair a missing light map.
      const light = Promise.all([shadow.decode(), relief.decode()]).catch(() => { failed = true; });
      await Promise.all([depth.decode(), light]);
      if (!active() || large !== (canvas.width > 1920)) return;
      gl = canvas.getContext("webgl2", {
        alpha: true, antialias: false, depth: false, premultipliedAlpha: true,
        powerPreference: "low-power"
      });
      if (!gl) {
        failed = true;
        return;
      }
      const info = gl.getExtension("WEBGL_debug_renderer_info");
      software = !!info && /swiftshader|llvmpipe|softpipe|software rasterizer/i.test(
        gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
      if (large && gl.getParameter(gl.MAX_TEXTURE_SIZE) < 3840) {
        maxUnits = 20;
        return;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
      draw = await renderer(depth, shadow, relief);
      detailed = large;
    } catch {
      // Retry with the smaller map before falling back to the still plate.
      if (large) maxUnits = 20;
      else failed = true;
    } finally {
      loading = false;
      sync();
    }
  }

  // Keep the still inversion during the approach, scroll and camera moves.
  // One quiet period covers both gestures and any trailing camera updates.
  let settling = 0;
  function settle() {
    if (!visible || !view.hasAttribute("data-entered") || reduced.matches || failed) return;
    clearTimeout(settling);
    settling = setTimeout(() => {
      settling = 0;
      sync();
    }, 120);
    if (frame) sync();
  }
  window.addEventListener("scroll", settle, {passive: true});

  function active() {
    return visible && view.hasAttribute("data-entered") && !settling && !document.hidden &&
      !reduced.matches && !failed && !canvas.hasAttribute("data-obscured") &&
      plate.complete && plate.naturalWidth > 0;
  }

  function sync() {
    if (!active()) {
      canvas.hidden = true;
      cancelAnimationFrame(frame);
      frame = 0;
      last = null;
      return;
    }
    // Keep the exact 96:73 plate ratio during object-fit cropping and zoom.
    // Use extra samples only on large displays with a fine pointer.
    // Allocate once for the fully revealed view, never on a scroll tick.
    const ratio = Math.max(1, window.devicePixelRatio || 1);
    const target = Math.max(view.clientWidth / 96, view.clientHeight / 73);
    const limit = !compact.matches && ratio * target > 20 ? maxUnits : 20;
    const units = Math.min(limit, Math.max(7, Math.ceil(1.16 * ratio * target)));
    if (canvas.width !== 96 * units || canvas.height !== 73 * units) {
      canvas.width = 96 * units;
      canvas.height = 73 * units;
      if (gl) gl.viewport(0, 0, canvas.width, canvas.height);
      last = null;
    }
    if (!loading && (!draw || (units > 20 && !detailed))) start(units > 20);
    if (draw && !frame) {
      readyAt = software ? performance.now() + 250 : 0;
      frame = requestAnimationFrame(tick);
    }
  }

  canvas.addEventListener("webglcontextlost", event => {
    event.preventDefault();
    failed = true;
    pending = null;
    misses = 0;
    fastFrames = 0;
    nativeTrial = false;
    maxUnits = 24;
    detailed = false;
    gl = draw = null;
    sync();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    failed = false;
    sync();
  });
  // A srcset switch can abort img.decode(). Follow the selected image's
  // load state separately from failures of the WebGL maps.
  plate.addEventListener("load", sync);
  plate.addEventListener("error", sync);
  // Moving between monitors can change pixel density without a CSS resize.
  function watchDensity() {
    const density = matchMedia(`(resolution: ${window.devicePixelRatio || 1}dppx)`);
    density.addEventListener("change", () => {
      watchDensity();
      sync();
    }, {once: true});
  }
  watchDensity();
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
  compact.addEventListener("change", sync);
  window.addEventListener("resize", sync, {passive: true});
  new MutationObserver(sync).observe(canvas, {attributeFilter: ["data-obscured"]});
  new MutationObserver(() => {
    if (view.hasAttribute("data-entered")) settle();
    else sync();
  }).observe(view, {attributeFilter: ["data-entered"]});
  new IntersectionObserver(entries => {
    const entry = entries[entries.length - 1];
    visible = entry.isIntersecting && entry.intersectionRatio > 0;
    if (visible) settle();
    else sync();
  }, {threshold: 0.001}).observe(view);
})();
