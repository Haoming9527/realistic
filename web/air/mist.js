export const mist = `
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
`;
